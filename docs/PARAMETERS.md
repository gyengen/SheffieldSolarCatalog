# User controls and fixed segmentation settings

Users control data selection, execution hardware, outputs, and figure style.
The scientific segmentation settings are fixed and documented.

## Data: `ssc.download()` and `ssc.run()`

| Argument | Default | Meaning |
|---|---|---|
| `start` | required | Start time in UTC |
| `end` | `None` | Exclusive end in UTC. Omit for one observation |
| `cadence` | `60` | Positive whole minutes between observations |
| `email` | `None` | Registered JSOC email; otherwise `JSOC_EMAIL` |
| `data_dir` | `ssc_data` | Raw data cache directory |
| `poll_seconds` | `10` | JSOC export polling interval |
| `max_wait_polls` | `60` | Maximum JSOC export polls |
| `harp_tolerance_minutes` | `12` | Maximum image-to-HARP time difference |

`ssc.load(data_dir, start=None, end=None, harp_tolerance_minutes=12)` uses
cached files without another download.

## Execution: `ssc.contour()` and `ssc.run()`

| Argument | Default | Meaning |
|---|---|---|
| `device` | `"auto"` | CUDA when available, otherwise CPU; can be `"cpu"` or `"cuda"` |
| `strict` | `False` | Raise on a region, observation, measurement or output error instead of logging and skipping |

These affect execution and error handling only.

## Long observations with `ssc.run()`

| Argument | Default | Meaning |
|---|---|---|
| `progress` | `None` | Automatic display in a terminal. Set `True` for a slot counter and estimated time remaining, or `False` to silence it |
| `streaming` | `True` | Process one observation at a time and return a disk-backed `CatalogIndex` |
| `resume` | `True` | Reuse matching completed observations in `out_dir` when streaming |
| `local` | `False` | Use raw observations already in the data directory with the streaming workflow |
| `quality` | `"flag"` | Record data quality warnings. Use `"strict"` to screen flagged observations |

Use `ssc.plan(...).summary()` to inspect a request. `streaming=False` returns an in-memory `Catalog`. The eager mode has no recovery or quality inventory. With streaming enabled, `resume=False` uses a new run directory when the destination is populated. See [long runs](STREAMING.md) for migration and recovery.

## Model and fixed segmentation settings

See [model preparation](MODEL_RELEASE.md) for checkpoint paths and environment overrides. U-Net inference and the 15% relative umbral contrast criterion are fixed scientific settings, not user-adjustable arguments. See [segmentation methodology](MODEL_CARD.md) for the full specification and limitations. The manifest records `method.umbra.screen="relative_contrast_v1"` and `minimum_relative_contrast=0.15`.

## Saving and figures

[Optional potential-field configuration](POTENTIAL.md) covers heights, footprints, magnetic columns, cube output and solver device. These outputs are experimental.

`Catalog.save()` / `ssc.run()` accept `out_dir="ssc_output"`,
`formats=("csv", "png")`, `full_disk=False`, and `style=PlotStyle()`.
See [output selection](OUTPUTS.md) for the columns and include_regions options. Formats include HTML, Parquet, `csv`, `sqlite`, `png`, `pdf`, and `fits`. `PlotStyle` changes
figure size, grids, resolution, colours, colormaps, and watermark only. A
`catalog_metadata.json` file records model and fixed refinement settings.
