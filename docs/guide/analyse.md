# 4. Inspect, analyse, and export

Once a run finishes, you can reopen the saved catalogue in any later Python session without repeating downloads or neural-network inference.

## 1. Reopen and verify completeness

Use `ssc.open_catalog()` to open a saved run directory, then check **coverage**, **failures**, and **file integrity** before analysing any numbers:

```python
import ssc

catalog = ssc.open_catalog("research-july")

# Check which requested slots succeeded, had no spots, or failed
print(catalog.coverage())
print(catalog.failure_table())

# Rehash saved products and raw inputs to confirm integrity
print(catalog.verify())
```

A successful `verify()` (`ok: True`) confirms file integrity, while `coverage()` and `failure_table()` tell you whether any requested slots were missing or rejected. Remember that a processed patch with no detected spots (`no_spots`) is different from a missing observation (`missing_continuum`, `missing_magnetogram`, or `missing_harp`).

## 2. Filter and extract measurement tables

Filter the catalogue to a specific active region (or time) with `select()`, then extract DataFrames at the level you need:

```python
region = catalog.select(noaa=13354)

# One row per whole spot, umbra, or active region per exposure
spots = region.spots(columns=["area_msh", "unsigned_flux_mx", "quality_flags"])
umbrae = region.umbrae()
regional = region.regions()

print(spots.head())
print(umbrae.head())
print(regional.head())
```

Use `spots()` and `umbrae()` when counting features—each returns one row per feature per exposure. By contrast, `catalog.measure()` returns the raw table where each feature can have separate `continuum` and `magnetogram` rows. For very large catalogues, use `catalog.iter_measurements()` to stream chunks instead of loading everything into memory at once.

> **Important:** Whole-spot area includes its umbrae, and `spot_id` values are local to each exposure (they do not track physical spots across frames). See the [Data dictionary](../DATA_DICTIONARY.md) for all column definitions and units.

## 3. Plot time-series evolution and cutouts

SSC provides built-in plotting helpers for both time-series trends and individual region cutouts:

```python
# Plot area and unsigned magnetic flux evolution for NOAA 13354
area_fig = region.plot_evolution("area_msh")
area_fig.savefig("area-evolution.png", bbox_inches="tight")

flux_fig = region.plot_evolution("unsigned_flux_mx")
flux_fig.savefig("flux-evolution.png", bbox_inches="tight")

# Plot the continuum cutout and contours for the first exposure
cutout_fig = region[0].plot()
cutout_fig.savefig("region-cutout.png", bbox_inches="tight")
```

Inspect evolution plots alongside `coverage()` and `quality_flags`. Note that magnetic measurements and potential-field products are experimental.

## 4. Export a subset or standalone report

You can export a filtered selection (such as a single NOAA active region) to its own clean directory or standalone HTML report using the same `formats` and `columns` options described in [Parameters and options](../PARAMETERS.md):

```python
region.export(
    "noaa-13354-results",
    formats=("csv", "sqlite"),
    columns="magnetic",
)
region.report("noaa-13354.html", columns="magnetic")
```

Always export into a fresh directory. When archiving or sharing results, keep the original run directory, input FITS files, `catalog_metadata.json`, `run_config.json`, `METHODS.md`, and `CITATION.bib` together—and review local paths before sharing.

---

[Next: 5. Long runs and recovery →](../STREAMING.md)
