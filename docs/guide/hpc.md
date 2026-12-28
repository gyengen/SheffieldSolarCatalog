# 8. Running SSC on HPC and Slurm

Practical guide for generating multi-year SDO/HMI catalogues on a shared Slurm cluster, based on December 2026 runs on the University of Sheffield's **Stanage** HPC.

> **Start with a small pilot.** Run a single 24-slot CPU job first to verify your environment, JSOC access, timings, and `cat.verify()` before submitting a full array. See [5. JSOC bulk export limits and polling reliability](../issues/jsoc-export-limits.md) for the upstream download rules.

## 1. Environment setup

1. **Build your environment on the target CPU architecture.** Clusters often mix architectures (e.g. Intel Ice Lake CPU nodes vs AMD Zen 3 GPU nodes) with separate module trees. Load modules and build your virtualenv on the same node type your batch jobs will use.
2. **Keep `$HOME` lean.** Store only the Python environment and cached U-Net weights (`unet_model.pth`) in `$HOME`. Put temporary FITS downloads and per-chunk outputs on scratch storage.
3. **Check worker internet access once** before submitting:

```bash
curl -sI https://jsoc.stanford.edu | head -n 5
ssc doctor
```

4. **Submit from a clean login shell.** Reset the environment at the top of your job script (`module purge`, unset `VIRTUAL_ENV`, `PYTHONHOME`, `PYTHONPATH`, reset `PATH`) so an interactive session on another node architecture cannot leak incompatible binaries and cause `Illegal instruction` crashes.

## 2. Why CPU arrays beat shared GPUs for JSOC runs

From a **24-slot CPU pilot** (`2023-07-01 00:00–04:48 UTC`, `cadence=12`, `batch_size=24`, `export_method="url-tar"`, 8 cores, `16G` RAM):

| Metric | Measured value | Notes |
| --- | ---: | --- |
| Slots completed | `24 / 24` (`0` gaps) | `verify()["ok"] == True`, `0` NaNs in area/flux |
| Total wall time | `1837.3 s` (`76.55 s/slot`) | Includes JSOC wait and transfer |
| `prepare_and_align` | `204.0 s` (`8.50 s/slot`) | Nested inside `segmentation` |
| `inference` (CPU U-Net) | `1115.9 s` (`46.50 s/slot`) | 60.7% of wall time (nested in `segmentation`) |
| `segmentation` (total) | `1336.7 s` (`55.70 s/slot`) | Includes `prepare_and_align` + `inference` |
| `measure` | `104.8 s` (`4.37 s/slot`) | 69 columns + active-region totals |
| JSOC + overhead | `377.2 s` (`15.72 s/slot`) | Dominates at scale under rate limits |
| Temporary `raw/` FITS | `770.6 MiB` (`32.1 MiB/slot`) | Deleted per chunk after verification |
| Output `catalog.parquet` | `1.2 MiB` (`51.2 KiB/slot`) | 69 cols, Zstd (`regions.parquet`: `11 KiB`) |

*(A shared A100 GPU pilot was stopped before completion due to queue waits, CPU/GPU architecture mismatches, and per-user GPU limits—no GPU speedup is claimed.)*

When pulling from JSOC directly, **download limits set the total runtime**, not raw compute speed. CPU array tasks start promptly, avoid GPU queues, and easily keep up with JSOC.

## 3. Chunks, `batch_size`, and output formats

- **Chunk size (one array task per chunk):** Split long time ranges into equal chunks that fit comfortably inside your cluster's walltime. For example, `2010-05-01` → `2026-12-01` (`6,058` days, `726,960` slots at 12-min cadence) splits into **606 tasks of 10 days (`1,200` slots)** each (~20 h compute + wait time; allow **`48 h`** walltime).
- **`export_method="url-tar"` + `batch_size=120` *(SSC `0.4.1+`)*:** Packages each export into one temporary `.tar` archive (validated and removed automatically after atomic extraction). At 12-min cadence, `batch_size=120` fetches **1 full day per export** per series (`continuum`, `magnetogram`, `harp`). Both options are transport-only and excluded from `ssc-plan-1` recipes.
- **Polling defaults:** `poll_seconds=15` and `max_wait_polls=160` allow up to 40 min per export. SSC `0.4.1` retries brief status-check timeouts automatically.
- **Use `formats=("parquet",)` for large catalogue runs:** Native Zstd Parquet ([`ssc/parquet.py`](../../ssc/parquet.py)) streams in 4,096-row batches with fixed column types. Extrapolating from the active-Sun pilot (`51.2 KiB/slot`), 16.6 years at 12-min cadence is roughly **17–34 GiB** *(estimate only—depends on solar-cycle activity)*.
- **Avoid `formats=("fits",)` at high cadence:** Uncompressed `float64` cutouts produce tens of terabytes and millions of files. Run cutouts separately at daily cadence if needed.
- **Clean up `raw/` safely:** Only delete a chunk's temporary `raw/` directory after confirming `execution == "finished"` **and** `verify()["ok"] is True`. Natural HMI gaps (e.g. eclipses) still finish cleanly.

## 4. Two-file Slurm setup

Keep job submission and Python logic in **two separate files** instead of embedding Python inside a shell heredoc.

### File 1: `run_chunk.py`

Processes one 10-day chunk using SSC's public API, saves `coverage.parquet`, writes a `DONE` marker, and deletes temporary FITS files only after verification:

```python
"""Run one 10-day SSC catalogue chunk on a Slurm array worker."""

import json
import os
import shutil
import time
from datetime import datetime, timedelta
from pathlib import Path

import ssc

BASE = Path("<SCRATCH_DIR>/ssc_12m")
ORIGIN = datetime(2010, 5, 1)
MISSION_END = datetime(2026, 12, 1)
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

Thin Slurm wrapper that resets the environment, activates your virtualenv, and calls `run_chunk.py`:

```bash
#!/bin/bash
#SBATCH --job-name=ssc-12m
#SBATCH --partition=<PARTITION>
#SBATCH --array=1-606%24
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=48:00:00
#SBATCH --output=<SCRATCH_DIR>/ssc_12m/logs/chunk_%a-%A.out

set -euo pipefail
module purge || true
unset VIRTUAL_ENV PYTHONHOME PYTHONPATH
export PATH="/usr/local/bin:/usr/bin:/bin"

module load Python/3.12.3-GCCcore-13.3.0
source <VENV_PATH>/bin/activate

export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export JSOC_EMAIL=<YOUR_JSOC_EMAIL>

python <SCRIPT_DIR>/run_chunk.py
```

### Coordinating JSOC downloads across array workers *(concept)*

Because JSOC can restrict an email address to **one pending export at a time** (see [5. JSOC bulk export limits](../issues/jsoc-export-limits.md)), running the script above across many nodes without coordination will hit `status=7` errors. In practice, add a small download coordinator with three simple rules:

1. **One active download slot per email:** Guard exports across workers with a shared lock file on your parallel scratch filesystem (verify it supports POSIX locking first) so workers queue politely instead of colliding.
2. **Retry each series individually:** Each day fetches `continuum`, `magnetogram`, and `harp` in order. If a later series fails (`status=7`, incomplete download, or network timeout), keep the completed ones on disk and retry **only the missing series** with exponential backoff—never restart the whole day from scratch.
3. **Keep concurrency matched to downloads:** Check how many days finish downloading per hour after the first 1–2 hours, and set `--array=...%N` so workers stay productive without leaving idle jobs parked in the queue.

*(Implementation note: per-series locking is currently done outside SSC's public API; keep such wrappers small and separate from `run_chunk.py`, and always keep `resume=True` so interrupted chunks keep finished work.)*

## 5. Submit, monitor, and recover

Submit from a **clean login shell** (test one chunk first before launching the full array):

```bash
mkdir -p <SCRATCH_DIR>/ssc_12m/logs
sbatch --array=1 --time=02:00:00 submit_ssc.sh   # quick single-chunk smoke test
sbatch submit_ssc.sh                             # full array
```

Check queue state, completed chunks, and efficiency:

```bash
squeue --me -h -o "%t" | sort | uniq -c
ls <SCRATCH_DIR>/ssc_12m/chunks/*/out/DONE 2>/dev/null | wc -l
seff <JOBID>_1
sacct -j <JOBID> --format=JobID,State,Elapsed,TotalCPU,AllocCPUS,MaxRSS -P | head -n 20
```

Re-submit only failed or timed-out chunk IDs (`DONE` skips finished chunks; `resume=True` preserves committed slots):

```bash
sbatch --array=16,42,108 submit_ssc.sh
```

*(Note: after a restart with `resume=True`, SSC re-checks previously `failed` or missing single slots before moving on to remaining full-day batches—short `0`- or `1`-file checks around solar eclipses or known early-mission issues are normal.)*

## 6. Merging chunks into publishable shards

Slurm array tasks finish **out of order**. Once every chunk has a `DONE` flag and `coverage.parquet` is checked:

- Merge chunks **chronologically**, sorting within each chunk by `(time, feature_id, obs_type)`.
- Write **`~1 GiB` Zstd Parquet shards** (`ssc_spots_0001.parquet`, …) with modest row groups (e.g. `50k–100k` rows) for fast remote range queries. This fits under both **GitHub Releases' 2 GiB/file** limit and **Zenodo's 50 GB / 100 files** archival limit.
- Store `regions.parquet`, `coverage.parquet`, and a **`manifest.json`** (SHA-256 checksums, UTC bounds, row counts, byte sizes, SSC version, and model SHA-256) alongside the shards.
- Scratch storage is typically **not backed up**—archive final shards to persistent storage, Zenodo (canonical DOI), and/or GitHub Releases promptly.

---

**See also:** [5. Long runs and recovery](../STREAMING.md) · [6. Reproduce and share](../REPRODUCIBILITY.md) · [5. JSOC bulk export limits and polling reliability](../issues/jsoc-export-limits.md) · [Data dictionary](../DATA_DICTIONARY.md)
