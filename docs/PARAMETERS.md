# 3. Parameters and options

While [Configure preferences](CONFIGURATION.md) sets your personal defaults across sessions, **parameters** are the arguments you pass to `ssc.plan()` or `ssc.run()` for a **specific run**. Any preference (such as `device`, `data_dir`, `out_dir`, `formats`, `columns`, `progress`, or `resume`) can also be overridden per run.

## 1. Time window and data source

| Parameter | Default | What it controls |
| --- | --- | --- |
| `start` | *required* | Start time in UTC (e.g. `"2023-07-01 11:59:23"`). |
| `end` | `None` | Exclusive end time in UTC; omit for a single observation. |
| `cadence` | `60` | Positive whole minutes between requested slots. |
| `local` | `False` | When `True`, read FITS files from `data_dir` without contacting JSOC. |
| `harp_tolerance_minutes` | `12` | Maximum time difference allowed when matching HARP bitmaps to an observation. |
| `poll_seconds` | `10` | Seconds between JSOC export status polls. |
| `max_wait_polls` | `60` | Maximum number of JSOC export polls before timing out. |

## 2. Quality screening and error handling

| Parameter | Default | What it controls |
| --- | --- | --- |
| `streaming` | `True` | Process one observation at a time and return a disk-backed `CatalogIndex` (`False` keeps results in memory only). |
| `quality` | `"flag"` | `"flag"` records HMI quality warnings in `quality_flags`; `"strict"` rejects flagged observations. |
| `strict` | `False` | When `True`, stop immediately on the first observation or region error instead of logging and continuing. |

## 3. Outputs, columns, and figure styles

Pass these options to `ssc.plan()`, `ssc.run()`, or `region.export()`:

- **`formats`** — choose any combination of `"csv"`, `"sqlite"`, `"parquet"`, `"fits"`, `"png"`, `"pdf"`, and `"html"`.
- **`columns`** — choose a preset (`"basic"`, `"morphology"`, `"magnetic"`, `"quality"`, or `"all"`) or pass an explicit list of column names (see the [Data dictionary](DATA_DICTIONARY.md)).
- **`include_regions`** (default `True`) — write active-region summary tables (`regions.csv` / `regions.parquet`) alongside spot rows.
- **`full_disk`** (default `False`) — also render full-disc overview figures with all numbered regions outlined.
- **`style`** (default `PlotStyle()`) — customise figure size, DPI, grid spacing, colours, colormaps, and watermarks.

## 4. Optional potential-field modelling

Pass `extrapolation=True` or a `PotentialField(...)` configuration to compute experimental potential-field extrapolations, magnetic energy, pressure, and decay-index profiles at multiple heights. See [Magnetic structure and potential fields](POTENTIAL.md) for parameters and scientific limitations.

## Fixed segmentation settings

U-Net whole-spot segmentation and the 15% relative umbral contrast check (`method.umbra.screen="relative_contrast_v1"`) are fixed and cannot be overridden per run. See [Sunspot segmentation](MODEL_CARD.md) for details.

---

[Next: 4. Inspect, analyse, and export →](guide/analyse.md)
