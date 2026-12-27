# 5. Long runs and recovery

By default (`streaming=True`), `ssc.plan(...).run()` and `ssc.run(...)` run in **streaming mode**: SSC processes **one observation slot at a time** and commits each completed slot immediately to an internal index (`.ssc/index.sqlite`) rather than holding every image in memory (`streaming=False` or `ssc.download()` + `ssc.contour()`). If your laptop sleeps, a network request drops, or a cluster job hits a wall-time limit, all completed work is preserved.

## 1. Resume an interrupted run

To continue an interrupted run, either re-run the exact same Python script (with `resume=True`, the default) or run `ssc resume` from the terminal:

```bash
ssc resume research-july
```

SSC skips observations that are already committed, re-requests only missing or incomplete slots, and rebuilds the public `catalog.csv`, `catalog.sqlite`, and `report.html` snapshots once finished. Call `ssc.enable_logging("INFO")` in Python scripts if you want detailed per-slot progress logs during long runs.

> **Starting fresh in a populated folder?** Pass `resume=False` to write a new run into a separate `run-<id>` subfolder inside `out_dir` without overwriting earlier results. If you change scientific settings (such as time range, cadence, `quality`, or model weights), use a new `out_dir`.

## 2. Handle failed or missing slots

By default (`strict=False`), SSC logs individual slot errors and continues processing the rest of the time series, recording any gaps in `catalog.failure_table()` (see [2. Plan and run a time series](guide/workflow.md#3-check-the-completed-catalogue)). If you prefer a run to stop immediately on the first error, pass `strict=True` (or `--strict` on the CLI).

## 3. Move raw data or clean up temporary files

If you move your raw `hmi/` FITS archive to another folder such as `/archive/hmi`, update the catalogue's internal file paths by SHA-256 checksum without re-running inference:

```python
import ssc

catalog = ssc.open_catalog("research-july")
catalog.relink("/archive/hmi")
print(catalog.verify())
```

If an interrupted run left behind unreferenced temporary folders under `products/`, you can preview and remove them safely without touching raw FITS files or committed results:

```python
# List orphan product directories without deleting anything
print(catalog.cleanup())

# Remove only unreferenced attempt directories
catalog.cleanup(dry_run=False)
```

## Working with very large catalogues

- Use `catalog.iter_measurements()` instead of `catalog.measure()` to stream measurement tables in chunks without loading everything into memory.
- Use `catalog.iter_files()` instead of `catalog.files` to iterate over exported product paths lazily.
- For large multi-day JSOC downloads, pass `export_method="url-tar"` (CLI: `--export-method url-tar`) to fetch each series batch as a single temporary `.tar` archive instead of individual FITS HTTP requests, and adjust `batch_size` (default `24` slots; CLI: `--batch-size`) to keep each export comfortably below JSOC's automatic size limit while allowing ~2× the single-batch disk space during extraction. The `.tar` archive is deleted immediately after extraction; remove processed raw FITS files externally once a chunk is verified if scratch disk is limited.
- On HPC clusters (e.g. Slurm), give each worker a distinct time range, a separate `out_dir`, and either a separate `data_dir` per worker or pre-downloaded FITS files read with `local=True` (avoid pointing concurrent JSOC-downloading workers at the same writable `data_dir`). Combine exported tables after verifying coverage.

---

[Next: 6. Reproduce and share →](REPRODUCIBILITY.md)
