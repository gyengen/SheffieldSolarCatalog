# 4. Analyse and export

After [Step 3: Inspect the segmentation](segmentation.md), use the same `research-july/` catalogue to extract measurements, plot active-region evolution and export results. You can reopen it in a later Python session without repeating downloads or neural-network inference.

## 1. Reopen and verify completeness

If you are starting a new session, reopen the catalogue and repeat the **coverage**, **failure** and **file integrity** checks from [Step 2](workflow.md#3-check-the-completed-catalogue). If you are continuing in the same session and the catalogue has not changed, reuse `catalog` and proceed to Section 2.

```python
import ssc

catalog = ssc.open_catalog("research-july")

# Check which requested slots succeeded, had no spots, or failed
print(catalog.coverage())
print(catalog.failure_table())

# Rehash saved products and raw inputs to confirm integrity
print(catalog.verify())
```

Confirm both `'ok': True` **and** `'gaps': 0` in `catalog.verify()`—`verify()` can return `'ok': True` when existing files are intact even if some slots failed or were missing (`'gaps' > 0`). Also remember that a processed patch with no detected spots (`no_spots`) differs from a missing observation (`missing_continuum`, `missing_magnetogram`, or `missing_harp`).

## 2. Filter and extract measurement tables

Filter the catalogue to a specific NOAA active region (or time) with `select()`, then extract DataFrames at the level you need:

```python
region = catalog.select(noaa=13354)

# One row per whole spot, umbra, or active region per exposure
spots = region.spots(columns=["area_msh", "lat_deg", "lon_deg", "quality_flags"])
umbrae = region.umbrae()
regional = region.regions()

print(spots.head())
print(umbrae.head())
print(regional.head())
```

Use `spots()` and `umbrae()` when counting features—each returns one row per feature per exposure (with magnetic flux joined from the magnetogram; note that all magnetic quantities are **experimental**). By contrast, `catalog.measure()` returns the full raw table containing `whole_spot`, `umbra`, and `penumbra_only` rows across both `continuum` and `magnetogram` channels. For very large catalogues, use `catalog.iter_measurements()` to stream chunks from disk.

> **Important:** Whole-spot area (`area_msh`, in millionths of a solar hemisphere) includes its umbrae. Spots marked `unsplit` in `quality_flags` have whole-spot rows only. `spot_id` values are local to each exposure and do not track physical spots across frames. See [3. Data dictionary](../DATA_DICTIONARY.md) for all column definitions.

## 3. Plot time-series evolution

After [inspecting the segmentation](segmentation.md), plot regional time-series trends:

```python
# Plot total active-region whole-spot area evolution for NOAA 13354
area_fig = region.plot_evolution("area_msh")
area_fig.savefig("area-evolution.png", bbox_inches="tight")

```

Table queries (`spots()`, `regions()`, `plot_evolution()`) read only `.ssc/index.sqlite`. Keep the original FITS archive for image and mask inspection and reproducibility; if you move it, see [relinking raw files](../STREAMING.md#3-move-raw-data-or-clean-up-temporary-files). Always interpret evolution plots alongside `catalog.coverage()["flags"]` and per-feature `quality_flags`, as well as any segmentation problems identified in Step 3.

## 4. Export a subset or standalone report

You can export a filtered selection (such as a single NOAA active region) to its own clean directory or standalone HTML report using the same `formats` and `columns` options described in [2. Parameters reference](../PARAMETERS.md):

```python
region.export(
    "noaa-13354-results",
    formats=("csv", "sqlite"),
)
region.report("noaa-13354.html")
```

Always export into a fresh directory. Note that `region.export()` creates a standalone snapshot (`selection.json`, CSV/SQLite tables)—it does **not** write `.ssc/index.sqlite` and cannot be reopened with `ssc.open_catalog()`. When archiving a study, keep the full original run directory (which already contains `catalog_metadata.json`, `run_config.json`, `METHODS.md`, and `CITATION.bib`) together with your raw FITS archive (`data_dir`), and review local paths before sharing.

---

[Next: 5. Long runs and recovery →](../STREAMING.md)
