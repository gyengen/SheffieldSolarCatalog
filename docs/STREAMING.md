# 5. Long runs and recovery

When you run a time series with `ssc.plan(...).run()` or `ssc.run(...)`, SSC processes **one observation at a time** and commits each completed slot immediately to an internal index (`.ssc/index.sqlite`). If your laptop sleeps, a network request drops, or a job hits a cluster time limit, completed work is preserved.

## 1. Resume an interrupted run

To continue an interrupted run, either re-run the exact same Python script (with `resume=True`, the default) or run `ssc resume` from the terminal:

```bash
ssc resume research-july
```

SSC skips observations that are already committed, re-requests only missing or incomplete slots, and rebuilds the public `catalog.csv`, `catalog.sqlite`, and `report.html` snapshots once finished.

> **Starting fresh in a populated folder?** Pass `resume=False` to write a new run into a separate `run-...` subfolder inside `out_dir` without overwriting earlier results. If you change scientific settings (such as time range, `quality`, or model weights), use a new `out_dir`.

## 2. Handle failed or missing slots

By default (`strict=False`), SSC logs individual slot errors and continues processing the rest of the time series. Use `catalog.failure_table()` to inspect any gaps:

```python
import ssc

catalog = ssc.open_catalog("research-july")
print(catalog.failure_table())
```

Each row shows the requested UTC slot, the stage where it stopped, the reason, and a suggested action. If you prefer a run to fail immediately on the first error, pass `strict=True` (or `--strict` on the CLI).

## 3. Move raw data or clean up temporary files

If you move your raw `hmi/` FITS archive to another disk or folder, update the catalogue's internal file paths by SHA-256 checksum without re-running inference:

```python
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
- On HPC clusters (e.g. Slurm), give each worker a distinct time range and a separate `out_dir`, then combine exported tables after verifying coverage.

---

[Next: 6. Reproduce and share →](REPRODUCIBILITY.md)
