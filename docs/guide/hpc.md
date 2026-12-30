# 8. Running SSC on HPC and Slurm

A general guide for running multi-year SDO/HMI catalogues on a shared Slurm cluster.

> **Start with a small pilot.** Run a single short job first to measure runtime per slot, scratch disk usage, and output size on your own hardware, and confirm `cat.verify()` passes before submitting a large array. See [5. JSOC bulk export limits and polling reliability](../issues/jsoc-export-limits.md) for upstream download constraints.

## 1. Environment setup

1. **Build your environment on the target node architecture.** Shared clusters often mix CPU architectures across partitions with separate module trees. Load modules and create your virtual environment on the same node type your batch jobs will run on.
2. **Keep `$HOME` lean.** Store only the Python environment (install with `python -m pip install "sheffield-solar-catalog[nn,parquet]"` when exporting Parquet tables) and cached model weights (`unet_model.pth`) in `$HOME`. Place temporary FITS downloads and per-chunk outputs on scratch storage.
3. **Verify worker access once** before submitting:

```bash
curl -sI https://jsoc.stanford.edu | head -n 5
ssc doctor
```

4. **Submit from a clean login shell.** Reset the environment at the top of your job script (`module purge`, unset `VIRTUAL_ENV`, `PYTHONHOME`, `PYTHONPATH`, reset `PATH`) so interactive settings from another node type cannot leak into batch jobs.

## 2. Choosing between CPU arrays and GPUs

The better choice depends on your cluster's queues and whether your job is **download-bound** or **compute-bound**:

- **CPU arrays** are a practical option when pulling data directly from JSOC, where remote export limits, rather than local inference speed, often cap overall throughput. On shared clusters, CPU partitions also tend to have shorter queue waits and fewer environment mismatches across node types.
- **GPUs** are a better fit when observations are already staged locally, when processing large offline archives, or when your cluster offers reliable, low-wait GPU access.

Measure both options on a small pilot on your target cluster before committing to a full-scale run (see [Performance](../performance/index.md)).

## 3. Chunks, `batch_size`, and output formats

- **Chunk size (one array task per chunk):** Split long time ranges into equal chunks that fit comfortably inside your cluster's walltime limit, leaving headroom for remote download waits and retries. Smaller chunks finish earlier for spot-checking and reduce wasted work if a job is interrupted.
- **`export_method="url-tar"` and `batch_size` *(SSC `0.4.1+`)*:** Packages each export window into a single temporary `.tar` archive (validated and removed automatically after extraction). Larger `batch_size` values reduce request overhead; for example, `batch_size=120` covers one full day per export at 12-minute cadence. Both options affect transport only and are excluded from `ssc-plan-1` recipes.
- **Polling, retries, and patch-series resume:** `poll_seconds` and `max_wait_polls` control how long SSC waits for each export (e.g. `poll_seconds=15`, `max_wait_polls=160` gives up to 40 minutes). SSC `0.4.1+` retries brief status-check timeouts automatically. SSC `0.4.2+` also retries transient empty/non-JSON poll responses (`status=4`) and `ConnectionResetError`, and re-exports only missing series on single-slot resume retries. SSC `0.4.3+` writes `regions_enriched.parquet` natively alongside `regions.parquet`, and SSC `0.4.4` resumes science-compatible `0.4.1`–`0.4.3` checkpoints while recording transition provenance.
- **Output format:** Prefer `formats=("parquet",)` for large catalogue-only runs (requires `pyarrow` via `[parquet]`). Native Zstd Parquet ([`ssc/parquet.py`](../../ssc/parquet.py)) streams in 4,096-row batches with fixed column types and compact disk usage. Avoid `formats=("fits",)` for high-cadence multi-year runs, as full-precision cutouts grow very large in both disk space and file count; if cutouts are needed, consider a separate lower-cadence run.
- **Measure before extrapolating:** Catalogue size varies strongly with solar-cycle activity and active-region count. Estimate total storage from your own pilot across representative quiet and active periods.
- **Clean up `raw/` safely:** Only delete a chunk's temporary FITS directory after confirming both `summary["execution"] == "finished"` and `verify()["ok"] is True`. Natural data gaps (such as eclipses) still allow a chunk to finish cleanly.

## 4. Two-file Slurm setup

Keep job submission and Python logic in **two separate files** rather than embedding Python inside a shell heredoc.

### File 1: `run_chunk.py`

Processes one time chunk using SSC's public API, exports `coverage.parquet`, writes a `DONE` marker, and deletes temporary FITS files only after verification:

```python
"""Run one SSC catalogue chunk on a Slurm array worker."""

import json
import os
import shutil
import time
from datetime import datetime, timedelta
from pathlib import Path

import ssc

BASE = Path("<SCRATCH_DIR>/ssc_run")
ORIGIN = datetime(2023, 7, 1)  # Replace with your start date (UTC)
MISSION_END = datetime(2023, 8, 1)  # Replace with your end date (UTC, exclusive)
CHUNK_DAYS = 10


def main() -> None:
    tid = int(os.environ["SLURM_ARRAY_TASK_ID"])
    start = ORIGIN + timedelta(days=(tid - 1) * CHUNK_DAYS)
    end = min(MISSION_END, start + timedelta(days=CHUNK_DAYS))
    if start >= MISSION_END:
        return

    chunk_dir = BASE / "chunks" / f"chunk_{tid:04d}"
    raw_dir, out_dir = chunk_dir / "raw", chunk_dir / "out"
    done_flag = out_dir / "DONE"
    if done_flag.exists():
        print(f"chunk_{tid:04d} already DONE; skipping.")
        return

    ssc.enable_logging("INFO")
    t0 = time.perf_counter()
    cat = ssc.plan(
        start.strftime("%Y-%m-%d 00:00:00"),
        end.strftime("%Y-%m-%d 00:00:00"),
        cadence=12,
        data_dir=raw_dir,
        out_dir=out_dir,
        formats=("parquet",),
        columns="all",
        include_regions=True,
        device="cpu",
        export_method="url-tar",
        batch_size=120,
        poll_seconds=15,
        max_wait_polls=160,
        resume=True,
        progress=False,
    ).run()
    elapsed = time.perf_counter() - t0

    summary = cat.summary()
    verify = cat.verify()
    cat.coverage().to_parquet(out_dir / "coverage.parquet", index=False)
    print(f"Finished chunk_{tid:04d} in {elapsed / 3600:.2f} h | verify_ok={verify['ok']}")

    if summary["execution"] == "finished" and verify["ok"]:
        done_flag.write_text(json.dumps({"elapsed_s": round(elapsed, 1), "summary": summary}, indent=2))
        if raw_dir.exists():
            shutil.rmtree(raw_dir)


if __name__ == "__main__":
    main()
```

### File 2: `submit_ssc.sh`

Thin Slurm wrapper that resets the environment, activates your virtual environment, and calls `run_chunk.py`:

```bash
#!/bin/bash
#SBATCH --job-name=ssc-catalog
#SBATCH --partition=<PARTITION>
#SBATCH --array=1-<N_CHUNKS>%<MAX_CONCURRENT>
#SBATCH --cpus-per-task=<CPUS>
#SBATCH --mem=<MEM>
#SBATCH --time=<WALLTIME>
#SBATCH --output=<SCRATCH_DIR>/ssc_run/logs/chunk_%a-%A.out

set -euo pipefail
module purge || true
unset VIRTUAL_ENV PYTHONHOME PYTHONPATH
export PATH="/usr/local/bin:/usr/bin:/bin"

module load <PYTHON_MODULE>
source <VENV_PATH>/bin/activate

export OMP_NUM_THREADS=<CPUS> OPENBLAS_NUM_THREADS=<CPUS> MKL_NUM_THREADS=<CPUS>
export JSOC_EMAIL=<YOUR_JSOC_EMAIL>

python <SCRIPT_DIR>/run_chunk.py
```

### Coordinating JSOC downloads across array workers *(concept)*

When multiple array tasks pull from JSOC under the same email address, uncoordinated requests can hit `status=7` pending-export limits (see [5. JSOC bulk export limits and polling reliability](../issues/jsoc-export-limits.md)). For large online runs, add a lightweight download coordinator following three principles:

1. **Limit active exports per email:** Use a shared lock on scratch storage (confirm your filesystem supports locking first) so workers take turns rather than colliding.
2. **Retry each series individually:** Each window fetches `continuum`, `magnetogram`, and `harp`. If a later series fails (`status=7`, incomplete download, or timeout), keep completed series on disk and retry only the missing one with backoff.
3. **Match concurrency to download throughput:** Observe how many days arrive per hour once the array settles, and tune `<MAX_CONCURRENT>` so workers stay busy without sitting idle in a lock queue.

*(Implementation note: per-series locking is currently outside SSC's public API. Keep any coordinator small and separate from `run_chunk.py`, and always keep `resume=True` so interrupted jobs retain finished work.)*

## 5. Submit, monitor, and recover

Submit from a **clean login shell**, starting with one chunk as a smoke test:

```bash
mkdir -p <SCRATCH_DIR>/ssc_run/logs
sbatch --array=1 --time=02:00:00 submit_ssc.sh   # single-chunk smoke test
sbatch submit_ssc.sh                             # full array
```

Monitor queue state, finished chunks, and resource efficiency:

```bash
squeue --me -h -o "%t" | sort | uniq -c
ls <SCRATCH_DIR>/ssc_run/chunks/*/out/DONE 2>/dev/null | wc -l
seff <JOBID>_1
sacct -j <JOBID> --format=JobID,State,Elapsed,TotalCPU,AllocCPUS,MaxRSS -P | head -n 20
```

Re-submit only failed or timed-out chunk IDs (`DONE` skips finished chunks; `resume=True` preserves committed slots):

```bash
sbatch --array=<FAILED_IDS> submit_ssc.sh
```

*(After a restart with `resume=True`, SSC may re-check previously failed or missing individual slots before advancing to remaining full batches.)*

## 6. Merging chunks into publishable shards

Slurm array tasks finish **out of order**. Once every chunk has a `DONE` flag and `coverage.parquet` has been checked:

- Merge chunks **chronologically**, sorting within each chunk by `(time, feature_id, obs_type)`.
- Split large tables into **equal-sized Zstd Parquet shards** (check your target repository's current per-file and total-record limits before choosing shard size). Using modest row groups (e.g. `50k–100k` rows) improves HTTP range-query pruning for remote tools such as DuckDB or PyArrow.
- Keep `regions.parquet`, `regions_enriched.parquet`, `coverage.parquet`, and a **`manifest.json`** (checksums, UTC bounds, row counts, byte sizes, SSC version, and model digest) alongside the shards.
- Scratch storage is typically **not backed up**: copy final merged outputs to persistent storage and an archival repository promptly.

```bash
python3 explorer/scripts/merge_chunks.py \
  --chunks-dir <SCRATCH_DIR>/ssc_run/chunks \
  --out-dir <SCRATCH_DIR>/ssc_run/release_v1 \
  --catalogue-version catalog-v1.0 \
  --dataset-label "SSC 16.6-yr 12-min archive" \
  --cadence-min 12 \
  --target-shard-mib 950
```

---

**See also:** [Research workflow](index.md) · [← 7. Example workflow](../gallery/01_catalogue.ipynb) · [5. Long runs and recovery](../STREAMING.md) · [6. Reproduce and share](../REPRODUCIBILITY.md) · [5. JSOC bulk export limits and polling reliability](../issues/jsoc-export-limits.md) · [Data dictionary](../DATA_DICTIONARY.md)
