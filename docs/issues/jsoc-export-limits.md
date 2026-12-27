# 4. JSOC bulk export limits and polling reliability

**Operational limitation** · Observed on Stanford JSOC (`jsoc.stanford.edu`) during December 2026 live tests and Stanage HPC production runs

Pulling multi-year SDO/HMI data from JSOC is constrained primarily by **server-side pending-export limits and transient polling timeouts**, not by local CPU compute. This page records the exact failures observed, measured real-world throughput, and the mitigations built into SSC `0.4.1` and recommended HPC wrappers.

## 1. Per-email pending export limit (`status=7`)

JSOC rejects new export submissions when too many requests are pending for the same registered email address:

```text
drms.exceptions.DrmsExportError: User <email> has N pending export requests
(JSOC_..., ...); please wait until at least one request has completed before
submitting a new one. [status=7]
```

**Observed behaviour (27 December 2026):**
- **Unlocked Slurm array (`job 12790718`, `%10`):** Quickly hit `status=7` at **4 pending requests**, causing unguarded array tasks to crash sequentially through chunk IDs until cancelled.
- **Locked Slurm array (`job 12791973`, `%36`, 3 POSIX `flock` slots, `batch_size=120`, `url-tar`):** Even capped at **3 concurrent exports**, JSOC dynamically returned `status=7` with only **1–2 pending requests** (`has 1 pending export requests`, `has 2 pending export requests`).

## 2. Measured throughput vs optimistic estimates

During the first **127 minutes** of Stanage production array `12791973` (`batch_size=120`, `export_method="url-tar"`, 3 `flock` slots with exponential backoff retries):

| Snapshot | Elapsed | `continuum` | `magnetogram` | `harp` | Total batches | Rate (batches/h) | `status=7` retries | Worker state |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Early | `24 min` | — | — | — | `17` | `42.0` | — | `computing=2` |
| Mid | `77 min` | `19` (`2,245` files) | `13` (`1,525` files) | `9` (`6,776` files) | `41` | `31.9` | `28` | `computing=6`, `wait=27`, `retry=2` |
| Steady ramp | `127 min` | `34` (`3,977` files) | `19` (`2,230` files) | `14` (`9,134` files) | `67` | **`31.7`** | `37` | `computing=12`, `wait=24`, `retry=0` |

- **Last 50-minute delta (`77 → 127 min`):** `+26` batches (`31.2 batches/h`), `+9` `status=7` retries (rate halved compared to the opening 77 min), `+401` committed slots (`8.0 slots/min`).
- **Implied mission wall time:** At 3 product exports per day (`continuum`, `magnetogram`, `harp`), **`31.7 batches/h ≈ 10.4–10.6 days/h`**, implying **~24–28 days** for a 16.6-year (`6,058`-day) 12-minute run—substantially longer than the initial ~14–15 day estimate assuming 3 unthrottled streams.
- **Lock scrambling effect:** Acquiring separate locks per product (`continuum`, then `magnetogram`, then `harp`) lets some workers collect `continuum` quickly (`34`) while waiting behind others for `magnetogram` (`19`) and `harp` (`14`). Holding the lock during retry backoff (`60–300 s`) accounted for roughly ~12% of total lock-time across the first 127 min (`37` retries × ~1.25 min vs `381` lock-min), though sleeping on `status=7` also politely pauses new submissions while JSOC drains.
- **Sizing takeaway:** These limits mean adding more CPU nodes beyond `rate × compute_per_day` (here `~10.4 days/h × 2 h/day ≈ 21` active workers) **does not speed up JSOC**—extra workers sit idle waiting for locks and risk hitting Slurm walltime limits.

## 3. Transient polling timeouts in `drms`

In live tests on 27 December 2026 (2-slot `url-tar` exports on `2023-07-01`), `drms.ExportRequest.wait()` raised unhandled `urllib.error.URLError: <urlopen error timed out>` errors during polling on **3 of 3 fresh exports** even though the JSOC exports themselves completed normally.

**Mitigation in SSC `0.4.1`:** [`ssc/fetch.py`](../../ssc/fetch.py) wraps export polling in `_wait_for_export()`, retrying transient `URLError`, `TimeoutError`, `ConnectionResetError`, and HTTP `429`/`500`/`502`/`503`/`504` responses up to the `poll_seconds * max_wait_polls` deadline. Non-retryable `4xx` responses and DRMS export errors propagate immediately.

## 4. Practical mitigations

- **Use `export_method="url-tar"` and larger `batch_size`** (e.g. `batch_size=120` = 1 day at 12-min cadence; verified with no `status=3` "too large" rejections). Fewer, larger exports reduce request overhead per day of solar data.
- **Guard concurrent HPC jobs with a shared `flock` limiter + retry loop** (typically 2–3 slots per email, with exponential backoff `60 → 300 s` on `status=7` and transient network errors). See [8. Running SSC on HPC and Slurm](../guide/hpc.md) for the complete example wrapper.
- **Always run with `resume=True`.** Because `url-tar` extracts atomically via a temporary directory and `os.replace`, cancelling or timing out mid-batch leaves no corrupt FITS files and completed slots are skipped on restart.
- **Treat throughput numbers as point-in-time observations.** JSOC server load varies with traffic, maintenance windows, and holiday periods; plan conservative Slurm walltimes and monitor actual `batches/h` after the first 1–2 hours.
- **Consider a courtesy notice** to Stanford JSOC before sustained multi-terabyte archival pulls.

*(Transport options `export_method` and `batch_size` are deliberately excluded from `ssc-plan-1` recipes so acquisition tuning does not change scientific provenance.)*

---

**See also:** [8. Running SSC on HPC and Slurm](../guide/hpc.md) · [5. Long runs and recovery](../STREAMING.md) · [Known issues](../KNOWN_ISSUES.md) · [3. Early-mission HMI HARP header rotation mismatch](mharp-header-rotation.md)
