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

## Checkpoint

The weights are not included. SSC caches `unet_model_epoch_9.pth` at
`~/.cache/sheffield-solar-catalog/` by default and downloads it automatically
when absent and a real URL is configured.

| Environment variable | Meaning |
|---|---|
| `SSC_UNET_MODEL_URL` | Download URL when the checkpoint is not present |
| `SSC_UNET_CHECKPOINT` | Explicit local checkpoint path |
| `SSC_MODEL_CACHE_DIR` | Alternate cache directory |
| `SSC_UNET_MODEL_SHA256` | Explicit override of the registry SHA-256 |

The [model registry](MODEL_RELEASE.md) supplies the planned GitHub Releases address and pinned hash.

## Fixed U-Net inference

Internal constants in `ssc/neural.py`:

| Setting | Value |
|---|---:|
| Input | Single-channel grayscale HMI continuum, 4096 × 4096 |
| Tile stride | 1024 pixels |
| Overlap | 256 pixels; cosine-weighted probability averaging |
| Probability cutoff | 0.5 |
| HARP handling | Intersect predictions with finite continuum samples and bitmap codes 33 or 34 of each numbered HARP before labelling |
| Preprocessing | North-up, limb-darkening corrected, outer 1% trimmed |

Input scaling and vertical orientation follow the reference grayscale PNG path. SSC uses its own cosine-weighted merge.

## Fixed umbra detection

[Wang et al. (2026), Section 3.3](https://doi.org/10.3847/1538-4357/ae22d6) provide the peak-screen thresholds and the two-cluster approach. These are fixed in `ssc/detect.py`. The user selects observations, computing resources and outputs.

| Setting | Value |
|---|---|
| Parent | Retained eight-connected U-Net whole spot inside a numbered HARP |
| Intensity | Corrected continuum, clipped at zero, rounded to 256 levels through the full prepared disk maximum |
| Histogram | One count per foreground pixel, padded with zero counts at both ends |
| Eligible peaks | At least two peaks with height ≥10 pixels, prominence ≥2 and separation ≥90 bins |
| Split | Exact one-dimensional K-means with two clusters, per component, foreground only |
| Assignment | Darker cluster forms candidate umbrae, with ties in cost resolved at the lowest threshold |
| Retention | Both pixel count and absolute outer-contour area must exceed one |
| Unresolved parent | Keep the whole spot, mark `unsplit` and withhold the inner and penumbra-only measurements |

These choices are recorded in `catalog_metadata.json` under `method.umbra`. The per-observation alignment record contains the intensity scale and unsplit IDs. The [model card](MODEL_CARD.md) distinguishes the SSC adaptation from the published counting procedure.

Each core carries its parent whole-spot ID. Difference masks inherit the whole-spot ID. See the [data dictionary](DATA_DICTIONARY.md) for identity and units.

## Saving and figures

[Optional potential-field configuration](POTENTIAL.md) covers heights, footprints, magnetic columns, cube output and solver device. These outputs are experimental.

`Catalog.save()` / `ssc.run()` accept `out_dir="ssc_output"`,
`formats=("csv", "png")`, `full_disk=False`, and `style=PlotStyle()`.
See [output selection](OUTPUTS.md) for the columns and include_regions options. Formats include HTML, Parquet, `csv`, `sqlite`, `png`, `pdf`, and `fits`. `PlotStyle` changes
figure size, grids, resolution, colours, colormaps, and watermark only. A
`catalog_metadata.json` file records model and fixed refinement settings.
