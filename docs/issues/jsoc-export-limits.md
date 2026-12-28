# 5. JSOC bulk export limits and polling reliability

**Operational limitation** · Observed on `jsoc.stanford.edu` (27–28 December 2026)

Large SDO/HMI runs are capped by **Stanford JSOC export limits**, not local CPU speed.

## Key limits observed

- **`status=7` pending-export cap:** JSOC rejects new requests once an email hits its pending limit:
  ```text
  DrmsExportError: User <email> has N pending export requests (...);
  please wait until at least one request has completed... [status=7]
  ```
  - Unlocked array (`%10`, job `12790718`): rejected at **4** pending exports.
  - Sustained `url-tar` array (`%36`, 3 locks, job `12791973`): JSOC tightened to **1** pending export — **7 of 9** task failures hit `has 1 pending export requests [status=7]`.
- **Transient download drops:** Over 13 hours, 1 task hit `OSError: incomplete JSOC download for magnetogram` and 1 hit an SSL `TimeoutError`.
- **Polling timeouts in `drms`:** `drms.ExportRequest.wait()` lacks retry on transient `URLError` timeouts (hit 3/3 live 2-slot exports on 27 Dec 2026). **Fixed in SSC `0.4.1`** via `_wait_for_export()` in [`ssc/fetch.py`](../../ssc/fetch.py) (retries `URLError`, `TimeoutError`, `ConnectionResetError`, and HTTP `429`/`5xx`).

## Measured impact (job `12791973`, 3 locks, whole-batch retry)

| Elapsed | `continuum` | `magnetogram` | `harp` | `status=7` retries | Useful pace |
| --- | ---: | ---: | ---: | ---: | --- |
| `77 min` | `19` | `13` | `9` | `28` | ~`7.0` days/h |
| `13 h` | `197` | `102` | `71` | `289` | **`~5.2` days/h** |

**What went wrong (and why we changed the wrapper):**
Retrying `fetch._download_files()` from the top whenever `magnetogram` or `harp` failed **re-downloaded completed `continuum` and `magnetogram` batches** — wasting **157 of 370 exports (42%)** (`126` continuum + `31` magnetogram).

## What to do instead

1. **Use `1` `flock` lock per email** (not 3) to match JSOC's observed `1`-pending `url-tar` cap.
2. **Retry per series**, never the whole `continuum → magnetogram → harp` loop — completed series must stay kept on disk.
3. **Include transient download errors in retry:** `"status=7"`, `"pending export requests"`, `"incomplete JSOC download"`, `"expected one tar archive"`, `TimeoutError`, `URLError`, `ConnectionResetError`, and HTTP `429`/`5xx` (with exponential backoff `30 → 300 s`, e.g. 40 attempts).
4. **Use `export_method="url-tar"`, `batch_size=120`, and `resume=True`.** No `status=3` ("too large") errors were seen at 120 slots/day.
5. **Re-check pace after switching:** On 28 Dec 2026 we moved to job `12801723` (`%24`, 1 lock, per-series retry, `48 h` walltime); steady-state throughput for the fixed wrapper is not yet measured.

See [8. Running SSC on HPC and Slurm](../guide/hpc.md) for the updated script.

---

**See also:** [8. Running SSC on HPC and Slurm](../guide/hpc.md) · [Known issues](index.md) · [1. Readiness and general limitations](../KNOWN_ISSUES.md) · [4. Early-mission HMI HARP header rotation mismatch](mharp-header-rotation.md)
