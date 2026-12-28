# 8. Running SSC on HPC and Slurm

This guide covers practical lessons from running multi-year SDO/HMI catalogues on a shared Slurm cluster (based on December 2026 pilot and production runs on the University of Sheffield's **Stanage** HPC). It explains environment setup, why CPU arrays often outperform shared GPUs for JSOC-bound runs, chunking, `batch_size`, output formats, and example Slurm scripts with JSOC concurrency locking.

> **Before scaling up:** Complete a small **24-slot CPU pilot** first, verify the output with `cat.verify()`, and measure your real `s/slot`, raw FITS volume, and Parquet size before submitting hundreds of array tasks. See [5. JSOC bulk export limits and polling reliability](../issues/jsoc-export-limits.md) for upstream rate-limit behaviour.

## 1. Environment setup on shared clusters

1. **Match Python modules to the target node architecture.** Many HPC clusters mix CPU microarchitectures (for example, Intel Ice Lake on CPU nodes and AMD Zen 3 on GPU nodes) with separate module trees. Build your virtual environment on the **same architecture** your batch jobs will run on.
2. **Keep the environment small and clean inside `$HOME`.** With `formats=("parquet",)` and automatic cleanup of temporary `raw/` FITS files after verification, your home directory only holds the Python venv and the cached U-Net weights (`unet_model.pth`). Put scratch downloads and per-chunk outputs on parallel scratch storage (e.g. `/mnt/parscratch`).
3. **Check compute-node outbound access before submitting.** Some clusters block internet access on worker nodes; test reaching `jsoc.stanford.edu` from a worker node first:

```bash
curl -sI https://jsoc.stanford.edu | head -n 5
ssc doctor
```

4. **Always submit from a clean login shell and sanitise the job environment.** Inheriting an active login/interactive venv from one CPU architecture onto a different architecture can cause `Illegal instruction (core dumped)` crashes at runtime. Always include `module purge`, `unset VIRTUAL_ENV PYTHONHOME PYTHONPATH`, and an explicit `PATH` reset at the top of your `sbatch` script.

## 2. CPU arrays vs GPUs for JSOC-bound catalogues

In a **24-slot CPU pilot** (`2023-07-01 00:00–04:48 UTC`, `cadence=12`, `batch_size=24`, `export_method="url-tar"`, 8 Ice Lake CPU cores, `16G` RAM):

| Metric | Measured value | Notes |
| --- | ---: | --- |
| Slots completed | `24 / 24` (`0` gaps) | `verify()["ok"] == True`, `0` NaNs in area/flux |
| Total wall time | `1837.3 s` (`76.55 s/slot`) | Includes JSOC export wait and transfer |
| `read` | `18.5 s` (`0.77 s/slot`) | FITS loading |
| `prepare_and_align` | `204.0 s` (`8.50 s/slot`) | Nested inside `segmentation` |
| `inference` (CPU U-Net) | `1115.9 s` (`46.50 s/slot`) | **60.7%** of total wall time (nested in `segmentation`) |
| `segmentation` (total) | `1336.7 s` (`55.70 s/slot`) | Includes `prepare_and_align` + `inference` |
| `measure` | `104.8 s` (`4.37 s/slot`) | 69 columns + active-region totals |
| JSOC + overhead | `377.2 s` (`15.72 s/slot`) | Variable; dominates at scale under rate limits |
| Temporary `raw/` FITS | `770.6 MiB` (`32.1 MiB/slot`) | Safe to delete once verified |
| Output `catalog.parquet` | `1.2 MiB` (`51.2 KiB/slot`) | 69 cols, Zstd compressed (`regions.parquet`: `11 KiB`) |

*(A GPU pilot on shared A100 nodes was abandoned before completion due to queue delays, architecture mismatch between CPU/GPU nodes, and per-user GPU limits—no GPU speedup number is claimed here.)*

**Rule of thumb:** When pulling directly from JSOC, **total wall time is capped by JSOC's single-email export throughput**, not by raw compute speed. A modest pool of CPU array tasks starts immediately, avoids GPU queue bottlenecks, and easily keeps pace with JSOC.

## 3. Choosing chunks, `batch_size`, `export_method`, and formats

### Chunk size (Slurm array task granularity)
Split the mission window into **equal-duration chunks** that finish comfortably inside your cluster's walltime limit:
- Example (16.6-year, 12-min mission `2010-05-01` → `2026-12-01` = `6,058` days = `726,960` slots):
  - **10 days (`1,200` slots) per task** → **`606` array tasks** (task `606` covers the final 8 days).
  - At ~`60–75 s/slot` compute, 10 days takes **~20 h** of compute plus lock wait time—target **`--time=48:00:00`** (well below typical 96 h cluster limits).
  - Smaller chunks finish sooner and produce early `DONE` flags for inspection; larger chunks reduce Slurm overhead but risk hitting walltime limits.

### `export_method="url-tar"` and `batch_size` *(SSC `0.4.1+`)*
- **`export_method="url-tar"`:** Bundles each export window into a single `.tar` archive instead of fetching dozens or hundreds of individual HTTP files, cutting round-trip overhead. SSC validates all tar members in two passes before extracting atomically into flat `.fits` files and always deletes the temporary `.tar`.
- **`batch_size=120`:** At 12-min cadence, `120` slots = **1 full day** per export per channel (`continuum`, `magnetogram`, `harp`). Verified in production without JSOC `status=3` ("request too large") rejections.
- **`poll_seconds=15`, `max_wait_polls=160`:** Allows up to `40 min` polling per export (SSC `0.4.1` also retries transient `URLError`/`TimeoutError`/`429`/`5xx` polling failures automatically).
- **Reproducibility note:** `export_method` and `batch_size` are transport settings and are intentionally excluded from `ssc-plan-1` recipes, so changing them does not alter scientific identity.

### Output formats & storage
- **Use `formats=("parquet",)` for catalogue-only large runs.** SSC's native Parquet writer ([`ssc/parquet.py`](../../ssc/parquet.py)) streams in 4,096-row batches with **Zstd compression**, fixed typed PyArrow schemas (`timestamp[us, tz=UTC]`, `int64`, `float64`, `string`), and atomic replacement.
  - Extrapolating from the single 24-slot active-Sun pilot (`51.2 KiB/slot`), a 16.6-year 12-min catalogue is roughly **~17–34 GiB** depending on average solar-cycle activity *(order-of-magnitude estimate, not a measured full-run size)*.
- **Avoid `formats=("fits",)` on full-mission high-cadence runs.** Writing uncompressed `float64` FITS cutouts per active region produces tens of terabytes and millions of files. If you need cutouts for machine learning, run a **separate compact daily-cadence cutout pass**.
- **Delete `raw/` per chunk only after verification.** Check both `summary["execution"] == "finished"` and `verify["ok"] is True` (natural HMI data gaps still allow `execution == "finished"` without blocking cleanup).

### Right-sizing `--array=...%N` concurrency
Match concurrency `N` to **measured JSOC supply × per-worker compute time**:
- On Stanage, an initial 3-lock run (`job 12791973`, `%36`, whole-batch retry) hit JSOC's **1-pending-export** `status=7` cap and wasted **42%** of exports on duplicate retries (`~5.2 days/h` useful pace over 13 h).
- Switching to **1 `flock` lock + per-series retry** (`job 12801723`, `%24`, `48 h` walltime) eliminates wasted re-downloads and releases idle nodes; measure your steady-state `batches/h` after the first hour before adjusting `%N`.

## 4. Example Slurm scripts

### A. Quick 24-slot pilot script (`ssc_pilot.sh`)

Always run a small single-job pilot first to verify your venv, JSOC access, timings, and output schema before launching a full array:

```bash
#!/bin/bash
#SBATCH --job-name=ssc-pilot
#SBATCH --partition=<PARTITION>
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=<SCRATCH_DIR>/ssc_pilot/pilot-%j.out

set -euo pipefail
module purge || true
unset VIRTUAL_ENV PYTHONHOME PYTHONPATH
export PATH="/usr/local/bin:/usr/bin:/bin"
module load Python/3.12.3-GCCcore-13.3.0
source <VENV_PATH>/bin/activate

export OMP_NUM_THREADS=8 OPENBLAS_NUM_THREADS=8 MKL_NUM_THREADS=8
export JSOC_EMAIL=<YOUR_JSOC_EMAIL>

python - <<'PY'
import json, time, ssc
from pathlib import Path

raw_dir = Path("<SCRATCH_DIR>/ssc_pilot/raw")
out_dir = Path("<SCRATCH_DIR>/ssc_pilot/out")

t0 = time.perf_counter()
cat = ssc.plan(
    "2023-07-01 00:00:00",
    "2023-07-01 04:48:00",
    cadence=12,
    data_dir=raw_dir,
    out_dir=out_dir,
    formats=("parquet",),
    columns="all",
    include_regions=True,
    device="cpu",
    export_method="url-tar",
    batch_size=24,
    resume=True,
    progress=False,
).run()
dt = time.perf_counter() - t0

print(f"DONE in {dt:.1f} s ({dt/24:.2f} s/slot)")
print("verify:", cat.verify()["ok"], "errors:", cat.verify()["errors"])
print(json.dumps(cat.summary(), indent=2))
PY
```

### B. Full-mission Slurm array with JSOC `flock` limiter (`ssc_12m_array.sh`)

JSOC enforces a **per-email pending export limit** (`status=7`; see [5. JSOC bulk export limits](../issues/jsoc-export-limits.md)). Running an unlocked array will rapidly crash through chunk IDs, and retrying `_download_files()` as a whole wastes completed `continuum`/`magnetogram` exports whenever a later series fails. The wrapper below uses **one POSIX `flock` slot** on shared scratch storage and retries **each series individually** with exponential backoff:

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

python - <<'PY'
import fcntl, json, os, random, shutil, tempfile, time, urllib.error, drms, ssc
from datetime import datetime, timedelta
from pathlib import Path
from ssc import fetch

BASE = Path("<SCRATCH_DIR>/ssc_12m")
LOCK_FILE = BASE / ".jsoc_0.lock"

def _acquire_jsoc_slot():
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    while True:
        fh = open(LOCK_FILE, "a+")
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fh
        except BlockingIOError:
            fh.close()
            time.sleep(random.uniform(5.0, 12.0))

def _locked_download(
    start, end, *, cadence, email, data_dir,
    poll_seconds, max_wait_polls, export_method="url",
):
    fetch.validate_export_method(export_method)
    email = email or os.environ.get("JSOC_EMAIL")
    t0 = fetch.to_datetime(start)
    t1 = fetch.to_datetime(end) if end is not None else None
    data_dir = Path(data_dir)
    obs_dir, harp_dir = data_dir / "obs", data_dir / "harp"
    obs_dir.mkdir(parents=True, exist_ok=True)
    harp_dir.mkdir(parents=True, exist_ok=True)
    queries = fetch.query_strings(t0, t1, cadence)

    t_wait = time.monotonic()
    fh = _acquire_jsoc_slot()
    waited = time.monotonic() - t_wait
    if waited > 15:
        print(f"[JSOC lock] acquired slot after waiting {waited:.0f} s", flush=True)
    try:
        files = {}
        for name, query in queries.items():
            folder = harp_dir if name == "harp" else obs_dir
            delay = 30.0
            for attempt in range(1, 41):
                try:
                    client = drms.Client()
                    print(f"[JSOC] {name} export ({export_method}): {query}", flush=True)
                    request = client.export(query, method=export_method, protocol="fits", email=email)
                    fetch._wait_for_export(
                        request, name,
                        timeout=poll_seconds * max_wait_polls,
                        sleep=poll_seconds,
                        retries_notfound=max_wait_polls,
                    )
                    if export_method == "url-tar":
                        with tempfile.TemporaryDirectory(dir=folder, prefix=".ssc-tar-") as tmp_dir:
                            table = request.download(tmp_dir)
                            if table["download"].isna().any():
                                raise OSError(f"incomplete JSOC download for {name}")
                            tar_paths = [Path(p) for p in table["download"].tolist()]
                            if not tar_paths:
                                files[name] = []
                            elif len(tar_paths) != 1:
                                raise OSError(f"expected one tar archive for {name}, got {len(tar_paths)}")
                            else:
                                files[name] = fetch._extract_tar_fits(tar_paths[0], folder)
                    else:
                        table = request.download(str(folder))
                        if table["download"].isna().any():
                            raise OSError(f"incomplete JSOC download for {name}")
                        files[name] = [Path(p) for p in table["download"].tolist()]
                    print(f"[JSOC] downloaded {len(files[name])} {name} file(s)", flush=True)
                    break
                except Exception as exc:
                    msg = str(exc)
                    retryable = (
                        "status=7" in msg
                        or "pending export requests" in msg
                        or "incomplete JSOC download" in msg
                        or "expected one tar archive" in msg
                        or isinstance(exc, (TimeoutError, urllib.error.URLError, ConnectionResetError))
                    )
                    if isinstance(exc, urllib.error.HTTPError) and exc.code not in (429, 500, 502, 503, 504):
                        retryable = False
                    if not retryable or attempt == 40:
                        raise
                    print(f"[JSOC] {name} attempt {attempt} failed ({exc}); retrying in {delay:.0f} s", flush=True)
                    time.sleep(delay)
                    delay = min(delay * 1.5, 300.0)
        return files
    finally:
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        fh.close()

fetch._download_files = _locked_download

tid = int(os.environ["SLURM_ARRAY_TASK_ID"])
origin = datetime(2010, 5, 1)
mission_end = datetime(2026, 12, 1)
start = origin + timedelta(days=(tid - 1) * 10)
end = min(mission_end, start + timedelta(days=10))
if start >= mission_end:
    raise SystemExit(0)

chunk_dir = BASE / "chunks" / f"chunk_{tid:04d}"
raw_dir = chunk_dir / "raw"
out_dir = chunk_dir / "out"
done_flag = out_dir / "DONE"
if done_flag.exists():
    print(f"chunk_{tid:04d} already DONE; skipping.")
    raise SystemExit(0)

print(f"=== chunk_{tid:04d}: {start:%Y-%m-%d} -> {end:%Y-%m-%d} ===", flush=True)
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
dt = time.perf_counter() - t0

summary = cat.summary()
verify = cat.verify()
cat.coverage().to_parquet(out_dir / "coverage.parquet", index=False)
print(f"Finished in {dt/3600:.2f} h | execution={summary['execution']} | gaps={summary['gaps']} | verify_ok={verify['ok']}")
print(json.dumps(summary, indent=2))

if summary["execution"] == "finished" and verify["ok"]:
    done_flag.write_text(json.dumps({"elapsed_s": round(dt, 1), "summary": summary, "verify_ok": True}, indent=2))
    if raw_dir.exists():
        shutil.rmtree(raw_dir)
PY
```

*(Note: verify that your shared scratch filesystem supports POSIX `flock` before relying on this wrapper. Also note the sleep trade-off: sleeping inside the lock on `status=7` throttles retries politely, whereas sleeping outside would release the lock faster on transient network errors.)*

### C. Submitting, monitoring, and re-running failed chunks

Submit from a **clean login shell** (not inside an interactive worker venv):

```bash
mkdir -p <SCRATCH_DIR>/ssc_12m/logs
sbatch ssc_12m_array.sh
```

Monitor progress, product download mix, and errors (verify `continuum`, `magnetogram`, and `harp` stay ~`1:1:1`):

```bash
JOBID=<ARRAY_JOB_ID>
squeue --me -h -o "%t" | sort | uniq -c
grep -hoE "\[JSOC\] downloaded [0-9]+ [a-z]+" <SCRATCH_DIR>/ssc_12m/logs/chunk_*-${JOBID}.out \
  | awk '{c[$4]++; f[$4]+=$3} END {for (k in c) printf "%-12s %d batches (%d files)\n", k, c[k], f[k]}'
echo "DONE: $(ls <SCRATCH_DIR>/ssc_12m/chunks/*/out/DONE 2>/dev/null | wc -l)"
echo "status=7 retries: $(grep -hc 'status=7' <SCRATCH_DIR>/ssc_12m/logs/chunk_*-${JOBID}.out | awk '{s+=$1} END {print s}')"
```

Check CPU and memory efficiency once tasks finish:

```bash
seff ${JOBID}_1
sacct -j ${JOBID} --format=JobID,State,Elapsed,TotalCPU,AllocCPUS,MaxRSS -P | head -n 20
```

Re-submit only incomplete or timed-out chunk IDs (`DONE` skips finished chunks; `resume=True` keeps partial progress):

```bash
sbatch --array=16,42,108 ssc_12m_array.sh
```

## 5. Merging chunks into publishable shards

Because Slurm array tasks complete **out of order**, merge chunks strictly chronologically (`chunk_0001 → chunk_0606`) after verifying every `DONE` flag and inspecting `coverage.parquet`:

- Sort rows within each chunk by `(time, feature_id, obs_type)`.
- Stream into equal-sized **`~1 GiB` Zstd Parquet shards** (`ssc_spots_0001.parquet`, …):
  - Fits under **GitHub Releases' 2 GiB/file** cap.
  - Fits comfortably inside **Zenodo's 50 GB / 100 files** archival record limit (for a citable DOI).
  - Use **modest Parquet row groups** (e.g. `50k–100k` rows) so remote query engines (DuckDB, Polars, PyArrow) prune HTTP `Range` reads down to a few megabytes.
- Keep `regions.parquet`, `coverage.parquet`, and a **`manifest.json`** (SHA-256 checksums, UTC bounds, row counts, byte sizes, SSC version, and model SHA-256) alongside the shards.
- Remember that `/mnt/parscratch` is typically **not backed up**—archive the merged shards to persistent storage, Zenodo, and/or GitHub Releases promptly.

---

**See also:** [5. Long runs and recovery](../STREAMING.md) · [6. Reproduce and share](../REPRODUCIBILITY.md) · [5. JSOC bulk export limits and polling reliability](../issues/jsoc-export-limits.md) · [Data dictionary](../DATA_DICTIONARY.md)
