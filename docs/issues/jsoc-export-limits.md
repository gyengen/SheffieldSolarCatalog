# 5. JSOC bulk export limits and polling reliability

**Operational limitation** · Observed on Stanford JSOC (`jsoc.stanford.edu`), December 2026

When generating a multi-year SDO/HMI catalogue directly from Stanford JSOC, **download limits, not computing power, set the pace.**

## What the limitation is

- **One email, limited queue (`status=7`):** JSOC stops accepting new export requests from an email address once too many are already waiting. In light tests it allowed up to **four** pending exports, but during a sustained multi-year pull it tightened down to **just one at a time**.
- **Occasional dropped connections:** Over long runs, individual file downloads sometimes come back incomplete or time out, and status checks can briefly fail to respond even though the server is still working. SSC `0.4.1+` automatically retries brief HTTP and timeout status checks (in [`ssc/fetch.py`](../../ssc/fetch.py)). SSC `0.4.2+` also retries transient empty/non-JSON poll responses (`status=4`) and `ConnectionResetError`, and re-exports only the missing series on single-slot resume retries. SSC `0.4.5` confirms zero-HARP quiet-Sun slots against `hmi.M_720s`. SSC `0.4.6` caps consecutive empty-JSON `status=4` poll responses (`MAX_EMPTY_JSON_POLLS = 6`, failing fast with `TimeoutError` instead of waiting for the full export deadline) and supports compatible resume from existing `0.4.1`–`0.4.5` checkpoints.

## What happened in practice

During our first sustained multi-year test, two problems combined to slow progress down:

1. **Duplicate downloads on retry:** Each day of solar data needs three separate exports (`continuum`, `magnetogram`, and `harp`). When one of the later exports was rejected by JSOC and our wrapper retried the whole day from the beginning, **already-finished downloads were thrown away and fetched again**. Roughly **4 in 10 exports were wasted duplicates**, cutting useful progress down to about **5 days of solar data per hour**.
2. **Too many workers waiting in line:** Because JSOC was effectively serving only one download stream at a time, adding more parallel workers did **not** make downloads faster. Most workers spent long stretches idle waiting for their turn instead of processing images.

## How to handle it well

- **Send one download at a time per email address.** Respecting JSOC's effective limit avoids rejection loops and stops workers from fighting over the queue.
- **Retry only what failed.** If the `magnetogram` or `harp` download drops or hits `status=7`, keep the completed `continuum` download on disk and retry only the missing channel, and retry brief incomplete-download and timeout errors with a short pause.
- **Balance workers to the download pace.** Check how many days of data arrive per hour after the first hour or two, and run just enough workers to keep processing smoothly without leaving idle machines parked in a queue.
- **Use packaged exports and `resume=True`.** Larger daily bundles reduce request overhead, and `resume=True` ensures that any interrupted run keeps all finished work and picks up cleanly from where it stopped.

*(Note: throughput changes with JSOC server load, so re-measure your own rate rather than assuming a fixed finish time. For a copy-ready cluster script and monitoring commands, see [8. Running SSC on HPC and Slurm](../guide/hpc.md).)*

---

**See also:** [8. Running SSC on HPC and Slurm](../guide/hpc.md) · [Known issues](index.md) · [1. Readiness and general limitations](../KNOWN_ISSUES.md) · [4. Early-mission HMI HARP header rotation mismatch](mharp-header-rotation.md)
