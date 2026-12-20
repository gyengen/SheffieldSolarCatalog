# 2. Parameters reference

While [Configuration reference](CONFIGURATION.md) covers persistent defaults saved across sessions, **parameters** are the arguments you pass to `ssc.plan()` or `ssc.run()` for a **specific run**. Any preference (`device`, `data_dir`, `out_dir`, `formats`, `columns`, `progress`, `resume`, `email`) can also be overridden per run.

## 1. Time window and data source

| Parameter | Default | Allowed values | What it controls |
| --- | --- | --- | --- |
| `start` | *required* | UTC string or `datetime` | Start time in UTC (e.g. `"2023-07-01 11:59:23"`). |
| `end` | `None` | UTC string, `datetime`, or `None` | Exclusive end time in UTC; omit for a single observation. |
| `cadence` | `60` | Positive integer (minutes) | Minutes between requested slots. |
| `local` | `False` | `True` or `False` | When `True`, read FITS files from `data_dir` without contacting JSOC. |
| `harp_tolerance_minutes` | `12` | Non-negative number | Maximum time difference allowed when matching HARP bitmaps to an observation. |
| `poll_seconds` | `10` | Positive number | Seconds between JSOC export status polls. |
| `max_wait_polls` | `60` | Positive integer | Maximum number of JSOC export polls before timing out. |

## 2. Quality screening and error handling

| Parameter | Default | Allowed values | What it controls |
| --- | --- | --- | --- |
| `streaming` | `True` | `True` or `False` | Process one observation at a time and return a disk-backed `CatalogIndex` (`False` keeps results in memory only). |
| `quality` | `"flag"` | `"flag"` or `"strict"` | `"flag"` records HMI quality warnings in `quality_flags`; `"strict"` rejects flagged observations. |
| `strict` | `False` | `True` or `False` | When `True`, stop immediately on the first observation or region error instead of logging and continuing. |

## 3. Outputs, columns, and figure styles

Pass these options to `ssc.plan()` or `ssc.run()`:

- **`formats`** (default `("csv", "png")`) — any non-empty combination of `"csv"`, `"sqlite"`, `"parquet"`, `"fits"`, `"png"`, `"pdf"`, and `"html"`.
- **`columns`** (default `"basic"`) — `"basic"`, `"morphology"`, `"magnetic"`, `"quality"`, `"all"`, or a custom list of column names (see the [Data dictionary](DATA_DICTIONARY.md)).
- **`include_regions`** (default `True`) — `True` or `False`; write active-region summary tables (`regions.csv` / `regions.parquet`) alongside spot rows.
- **`full_disk`** (default `False`) — `True` or `False`; also render full-disc overview figures with all numbered regions outlined.
- **`style`** (default `PlotStyle()`) — a `PlotStyle` instance to customise figure size, DPI, grid spacing, colours, colormaps, and watermarks.

## Fixed segmentation settings

U-Net whole-spot segmentation and the 15% relative umbral contrast check (`method.umbra.screen="relative_contrast_v1"`) are fixed and cannot be overridden per run. See [Sunspot segmentation](MODEL_CARD.md) for details.

---

See also: [Configuration reference](CONFIGURATION.md) · [Typical setup](guide/setup.md)
