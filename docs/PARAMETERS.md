# 2. Parameters reference

While [1. Configuration reference](CONFIGURATION.md) covers persistent defaults saved across sessions, **parameters** are the keyword arguments passed to `ssc.plan()` or `ssc.run()` for a **specific run**. Any preference (`email`, `device`, `data_dir`, `out_dir`, `formats`, `columns`, `progress`, `resume`) can also be overridden per run.

## 1. Time window and data source

| Parameter | Default | Allowed values | What it controls |
| --- | --- | --- | --- |
| `start` | *required* | UTC string or `datetime` | Start time in UTC with whole seconds (no microseconds; e.g. `"2023-07-01 11:59:23"`). |
| `end` | `None` | UTC string, `datetime`, or `None` | Exclusive end time in UTC; omit for a single slot. When supplied, `end - start` must be a whole number of minutes. |
| `cadence` | `60` | Positive integer (minutes) | Spacing in minutes between requested slots (`start + i × cadence`). |
| `local` | `False` | `True` or `False` | Read FITS files from `data_dir` without contacting JSOC. Overridden to `True` when `offline=True` is configured. |
| `harp_tolerance_minutes` | `12` | Non-negative number | Maximum time difference allowed when matching HARP bitmaps to a continuum exposure. |
| `export_method` | `"url"` | `"url"` or `"url-tar"` | JSOC export transport. `"url-tar"` downloads one temporary tar archive per series, safely extracts `.fits` files into `obs/` or `harp/`, and deletes the archive immediately (uses ~2× batch disk space briefly). CLI: `--export-method`. |
| `batch_size` | `24` | Positive integer | Number of requested slots per streaming JSOC export batch (ignored when `streaming=False`). CLI: `--batch-size`. |
| `poll_seconds` | `10` | Positive number | Seconds between JSOC export status polls. |
| `max_wait_polls` | `60` | Positive integer | Maximum number of JSOC export polls before raising `TimeoutError`. |

## 2. Execution, quality screening, and error handling

| Parameter | Default | Allowed values | What it controls |
| --- | --- | --- | --- |
| `streaming` | `True` | `True` or `False` | When `True`, process one observation at a time and return a disk-backed `CatalogIndex`. Setting `streaming=False` runs in memory and returns a `Catalog`, but **cannot** be combined with `local=True`, `quality="strict"`, or `extrapolation` (raises `ValueError`), and ignores `resume` and `progress`. |
| `resume` | configured (`True`) | `True` or `False` | When `True`, reuse completed slots in `out_dir` if settings match (conflicting settings raise `ValueError`). When `False` and `out_dir` already exists, write to a fresh `run-<id>` subdirectory. |
| `progress` | configured (`True`) | `True`, `False`, or `None` | Show or hide the streaming progress bar (`None` auto-detects interactive terminals). |
| `quality` | `"flag"` | `"flag"` or `"strict"` | `"flag"` keeps observations with nonzero HMI `QUALITY` or `ARM_QUAL` headers and records those warnings in `catalog.coverage()["flags"]`; `"strict"` rejects flagged observations as `rejected_quality`. *(Distinct from per-feature `quality_flags` in spot tables.)* |
| `strict` | `False` | `True` or `False` | When `True`, stop immediately on the first observation or region error instead of logging and continuing. |

## 3. Outputs, columns, figures, and modelling

| Parameter | Default | Allowed values | What it controls |
| --- | --- | --- | --- |
| `formats` | configured (`("csv", "png")`) | Subset of `"csv"`, `"sqlite"`, `"parquet"`, `"fits"`, `"png"`, `"pdf"`, `"html"` (or `()`) | Output products to write alongside the streaming index. Passing `()` writes only `.ssc/index.sqlite` and metadata files. |
| `columns` | configured (`"basic"`) | `"basic"`, `"morphology"`, `"magnetic"`, `"quality"`, `"all"`, or list of column names | Measurement columns exported to CSV, SQLite, Parquet, and HTML (the streaming index always stores all 69 columns). See [3. Data dictionary](DATA_DICTIONARY.md#column-presets). |
| `include_regions` | `True` | `True` or `False` | Write active-region summary tables (`regions.*`, `regions_enriched.*`, and the SQLite `regions` / `regions_enriched` tables) alongside feature tables. |
| `full_disk` | `False` | `True` or `False` | Render full-disc overview figures with all numbered active regions outlined (when `"png"` or `"pdf"` is in `formats`) and switch magnetogram radial conversion to full-disc mode. |
| `style` | `None` | `ssc.PlotStyle` or `None` | Customise figure size, DPI, grid spacing, colours, colour maps, and watermarks (`None` uses default `PlotStyle()` when figures are generated). |
| `extrapolation` | `False` | `False`, `True`, or `ssc.PotentialField` | Enable experimental local potential-field extrapolation (`True` uses default `PotentialField()` heights and targets). Requires `streaming=True`. See [4. Magnetic structure and potential fields](POTENTIAL.md). |

## Fixed segmentation settings

U-Net whole-spot segmentation and the 15% relative umbral contrast check (`method.umbra.screen="relative_contrast_v1"`) are fixed and cannot be overridden per run. See [2. Sunspot segmentation](MODEL_CARD.md) for details.

---

See also: [1. Configuration reference](CONFIGURATION.md) · [3. Data dictionary](DATA_DICTIONARY.md) · [1. Typical setup](guide/setup.md)
