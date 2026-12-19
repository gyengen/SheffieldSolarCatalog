# Choosing your results

`formats` selects file types. `columns` selects the public measurements. `include_regions` switches the separate regional tables on or off. These options leave detection and scientific settings unchanged.

The default `basic` view includes experimental unsigned flux. For a geometry-only table choose `columns=["lat_deg", "lon_deg", "area_msh", "quality_flags"]`. See the [data dictionary](DATA_DICTIONARY.md) for units and definitions, the [optional magnetic tables](POTENTIAL.md#data-products) for model outputs and the [verification results](../VERIFICATION.md) for the checks performed. A streamed run also saves `METHODS.md`, `CITATION.bib` and `run_config.json`. Distribute `catalog_metadata.json` with every CSV to retain definitions and scientific status.

## Choose the right table

| You want to inspect | Start with | What to keep in mind |
| --- | --- | --- |
| Requested times and failures | `catalog.coverage()` | A missing slot differs from a processed quiet patch |
| Regional totals | `catalog.regions()` | Check overlapping HARPs before adding regions |
| One record per spot or core | `catalog.spots()` or `catalog.umbrae()` | For magnetic means use `columns="magnetic"` |
| Image-specific values | `catalog.measure()` | Filter by `obs_type` and `feature` before aggregating |
| Modelled profiles | `catalog.atmospheric_table("potential_field")` | Requires stored model results |

[Explore the HMI examples](gallery/index.md#real-hmi-observation) for worked selections from a real catalogue.

## Try a complete example offline

```python
import ssc

catalog = ssc.example(
    "output-example",
    formats=("csv", "sqlite", "html"),
    columns=["area_msh", "unsigned_flux_mx", "umbra_fraction"],
)
print(catalog.spots())
print(catalog.umbrae())
print(catalog.regions())
print(catalog.quality_report())
```

Open `report.html` in a browser. The [bundled sample](../examples/reference/report.html) runs without a server. It uses generated data and a deterministic mask. The same output options work with `ssc.run`, `ssc.plan`, `Catalog.save` and `CatalogIndex.export`.

| Choice | Intended use |
|---|---|
| `"basic"` | Default table with identifiers, area, location, unsigned flux, flags and area method |
| `"magnetic"` | Field and intensity means with units, four fluxes, coverage and magnetic centroid |
| `"morphology"` | Shape, position, umbral structure and contrast |
| `"quality"` | Measurement coverage, geometry, segmentation scores and warnings |
| `"all"` | All available columns, including the independent area estimator |
| List of exact names | Only the measurements requested, plus essential identifiers and the area method |

Run `print(ssc.output_columns("all"))` to see the names. `ssc.output_columns(["area_msh"])` previews a minimal table. SSC retains time, NOAA number, HARP number, feature, local spot ID, observation type and area method. SQLite also retains the primary key. For umbral associations include `parent_spot_id` in a custom export. Add `unit` when selecting field or intensity statistics.

## Change your mind without repeating inference

```python
catalog = ssc.open_catalog("output-example")
region = catalog.select(noaa=19999)
region.export("field-study", formats=("csv", "sqlite"), columns="magnetic")
region.export("areas", formats="csv", columns=["area_msh"], include_regions=False)
region.report("selected.html", columns="morphology", max_regions=5)
fig = region.plot_evolution("unsigned_flux_mx")
fig.savefig("flux.png")
```

Use a fresh export directory each time. The default streamed run keeps every measurement in its private index. Preserve the complete run directory for future exports and keep the original FITS files to redraw images. Compact exports reduce public file size. They do not reduce the private index. Older runs can only supply measurements that were stored. Missing fields in a re-export of an older index remain blank. Start a fresh run for the new scientific measurements.

`catalog.measure()` returns all image rows. `spots()` and `umbrae()` return one record per feature, joining magnetic flux to continuum geometry. Use the magnetic preset for magnetic means. Other presets use continuum statistics. `regions()` returns one row per exposure, NOAA and HARP. `plot_evolution()` shows each patch separately. It does not track individual spots. These convenience methods load the selection into memory. Select a subset or use `iter_measurements()` and streamed exports on long runs.

## Files and coverage

- `csv` writes `catalog.csv` and optionally `regions.csv`. `sqlite` provides the `spots` table and optionally `regions`. Streamed SQLite snapshots also offer the continuum-only `features` view, run metadata and coverage.
- `parquet` writes compressed tables with UTC timestamps. Install the extra with `python -m pip install ".[parquet]"`.
- `png`, `pdf` and `fits` use the existing image settings. Column selection applies to table products. FITS files retain label maps and geometry.
- `html` creates a self-contained preview with up to 500 regional records, 200 image measurement rows, 100 flagged or missing slots and 20 illustrated records. The first available exposure supplies the full-disc overview. The report shows selected area or unsigned flux trends when requested. Coverage, environment and stage times refer to the run. Stage timers can overlap. Use the tables for full analysis.
- Regional tables keep identification, counts and flags plus the requested area in MSH or magnetic fluxes. Summing overlapping HARPs can double count spots. Use `quality_flags` to inspect warnings. A missing slot has no region measurement. A processed empty numbered patch has zero detected spots.

For command-line runs use `--formats csv sqlite html --columns magnetic` or `--columns area_msh,unsigned_flux_mx --no-regions`. See the [data dictionary](DATA_DICTIONARY.md) for equations and units.

For the July reference run, inspect `july/products/<id>/AR2023-07-01/png/` for the file containing `13354.H9729.continuum`. The corresponding `fits/` directory contains prepared cutouts and labelled masks when FITS output is selected. Keep the hidden `.ssc` index with the complete run directory.
