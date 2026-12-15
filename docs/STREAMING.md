# Long observations and recovery

Use `ssc.plan(...).run()` or `ssc.run(...)` for long intervals. A `CatalogIndex` keeps the label images and measurement rows in a private SQLite index. Iteration reconstructs one region at a time. `catalog.measure()` loads the entire selected table, while `iter_measurements()` reads bounded chunks. `catalog[:10]` reads ten records in one ordered query. `catalog.coverage()` and `catalog.files` materialise the complete inventory and path list. Use `iter_files()` for large catalogues.

## How a run is stored

- `.ssc/index.sqlite` records run settings, nominal slots, raw inventory, segments, masks, rows, output pointers and reference hashes. The writer lock prevents concurrent updates.
- `products/<attempt>/` stores a separate immutable directory per committed set of images. Read the manifest or `catalog.iter_files()` for active products. Globbing old product folders may include superseded attempts.
- `catalog.csv` and `catalog.sqlite` are replaceable snapshots of current rows. `catalog_metadata.json` records slot status and file digests, including when the table has zero rows. Ship this file with CSV. The public database also has a coverage table.
- Raw files remain under `data_dir/obs` and `data_dir/harp`. Keep them for replotting and independent verification. Copy the entire run including its private index for resumable use. The private index stores local paths.

## Restart behaviour

Repeat the same request or use `ssc resume DIRECTORY`. The runner indexes at most 24 requested slots per remote batch and holds boundary slots for nearby HARPs. A missing member of a previously acquired batch triggers a fresh request for its individual slot. An interrupted batch can be acquired again. A completed resume can run offline. Configure the checkpoint for new inference and export credentials for new JSOC requests.

A fresh run with `resume=False` in a populated directory uses a distinct `run-…` child. Check `catalog.out_dir`. Earlier results are retained. A changed time range, quality policy, model digest, source code, product list or device request requires a fresh analysis. Changing only `PlotStyle` can rerender saved masks and products. A different rendering still needs the original images. An index from dev3 needs its original software. Preserve it and start the new version separately.

SSC writes a new product tree, then changes pointers, labels, measurements and coverage in one SQLite transaction. A failed retry retains the previous committed data privately with a stale flag. Normal queries omit stale results. A power loss can leave an unreferenced product directory or an older public snapshot. Resume to regenerate the public files before sharing. Use `catalog.cleanup()` to list unreferenced attempt directories. Only `catalog.cleanup(dry_run=False)` removes them. This never removes raw observations.

`strict=True` raises at the first observation error or gap. Permissive mode records individual processing failures, warns about gaps and continues. Configuration, acquisition, model, database and filesystem errors stop the run. `quality="strict"` is a separate screening decision. `catalog.failure_table()` shows slot, stage, reason, action and candidate NOAA/HARP pairs. Enable `ssc.enable_logging()` for tracebacks.

## Move and verify

```python
catalog = ssc.open_catalog("july")
catalog.relink("/archive/hmi")
print(catalog.verify())
```

Relinking matches SHA-256 values anywhere below the new directory and commits only after the full inventory matches. It changes local references. It does not move or delete the raw files. Keep the `obs/` and `harp/` layout for later acquisition. Ordinary resumes compare raw file sizes and modification times, and rehash saved masks and image products. Use full verification to catch same-size corruption. Integrity and completeness are separate, so also check the returned `gaps` count.

For Slurm, allocate one process per GPU, give each independent half-open range a different results directory and preserve HARP context at edges. Compare boundary coverage before combining exported tables. SSC does not coordinate distributed workers.


## Replaying a configuration

The [reproduction guide](REPRODUCIBILITY.md) explains the portable configuration, methods, citation, estimates and model digest. An analysis from dev7 or earlier retains its original inner labels. Reopening its archive never runs K-means. Start a fresh analysis to obtain the new split and its provenance.

## Correcting earlier measurements

Saved dev4 tables retain their original numbers. SSC labels those primary areas
with `gradient_product_v1` when reading the index. A new analysis uses
`spherical_jacobian_v1`. Use a separate destination for a new run and
keep the previous archive intact. The comparison fields `spherical_area_*`
already used the corner calculation in dev4.

If the dev4 index and original raw images are available, recalculate the
measurements of an individual region from its saved labels without running
the neural network again.

```python
import ssc

previous = ssc.open_catalog("previous-run")
for group in previous:
    updated = group.measure()
    print(updated[["feature_id", "area_method", "area_msh", "spherical_area_msh"]])
```

`previous.measure()` reads the archived table. Calling `group.measure()`
on a saved group recalculates from its pixel labels using the installed
version of SSC. For an entirely new catalogue with provenance and revised
products, use a fresh run directory. A single correction based on centroid
latitude cannot recover all the pixel-wise cross terms from an old CSV.
