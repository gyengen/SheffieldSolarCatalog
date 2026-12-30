## configure | Inspect or change preferences

**Returns** a `dict` of effective settings with resolved paths and the email masked. Calling without arguments only reads settings. Pass values to persist overrides, `None` to remove a single override, or `reset=True` alone to delete the preferences file.

```python
import ssc

print(ssc.configure())
ssc.configure(device="cpu", formats=("csv", "sqlite", "png"))
```

**If settings look wrong** check `JSOC_EMAIL`, `SSC_DEVICE`, `SSC_MODEL_CACHE_DIR`, and `SSC_CONFIG_FILE` first. Environment variables override saved values. Unknown preferences, invalid emails or devices, empty `formats`, or combining `reset=True` with other options raise `ValueError`. Boolean settings such as `offline` require a real boolean or raise `TypeError`. See [1. Configuration reference](../CONFIGURATION.md).

## download_model | Download and verify the U-Net weights

**Returns** the local `Path` to `unet_model.pth`. Checks if the checkpoint is already cached and passes SHA-256 verification before downloading.

```python
import ssc

path = ssc.download_model()
print(path)
```

**If the download fails** check your network connection, disable offline mode (when `offline=True` is configured, `download_model()` raises `RuntimeError`), or set `SSC_UNET_CHECKPOINT` to an existing verified file. A SHA-256 mismatch, non-HTTPS URL, or empty download raises `ValueError`; transfer or disk errors raise `OSError`. See [1. Install SSC and model](../start/install.md#3-download-the-u-net-model).

## check_environment | Check the device and weights

**Returns** a `dict` with `device`, `checkpoint` (`"local"`, `"download required"`, or `"unconfigured"`), `pinned`, and `blockers`. This is a local check: it makes no JSOC requests and downloads no weights. Omitting `device` uses your configured `device` or `SSC_DEVICE`.

```python
import ssc

check = ssc.check_environment(device="cpu")
print(check["device"], check["blockers"])
```

**If the device is unavailable** inspect `blockers`. Missing PyTorch and unavailable CUDA devices are reported here. A checkpoint marked `download required` still needs network access or `ssc.download_model()`. See [1. Install SSC and model](../start/install.md#3-download-the-u-net-model).

## self_test | Run verification and read the outcome

**Returns** a `Report` object (`status`, `passed`, `failed`, `blocked`, `skipped`, `exit_code`, `html_path`, `capabilities`, and `report.summary(suite)`). Omit `suite` to run all suites, or choose one of `"environment"`, `"acquisition"`, `"geometry"`, `"segmentation"`, `"measurements"`, `"magnetic_modelling"`, or `"reliability"`.

```python
import ssc

report = ssc.self_test(suite="environment", offline=True)
print(report.status, report.exit_code, report.html_path)
```

**If checks fail** open `report.html_path` or see [2. Running the test suite](../TESTING.md). Exit code `0` means passed (with or without skips), `1` means failed, and `2` means incomplete (including all-skipped runs). An unknown suite or `refresh=True` combined with `offline=True`, `data_dir`, or a non-acquisition suite raises `ValueError`; non-boolean flags raise `TypeError`.

## enable_logging | Show progress messages

**Returns** `None`. Enables the SSC logger in the current Python process. Call this before acquisition or processing to see diagnostic and progress messages.

```python
import ssc

ssc.enable_logging("INFO")
```

**If the level is rejected** use an uppercase logging level such as `"INFO"` or `"WARNING"`. An unknown level name raises `ValueError`.

## cite | Get the software citation

**Returns** a `str` for the installed version, or the supplied `version`. Keep the citation alongside the run configuration.

```python
import ssc

print(ssc.__version__)
print(ssc.cite(format="bibtex"))
```

**If formatting fails** use `"text"` or `"bibtex"`. An unsupported format or invalid `version` string raises `ValueError`. See [Project and citations](../about/index.md) for method and data attribution.

## download | Request observations from JSOC

**Returns** a time-ordered `list[Observation]` and saves FITS files in `data_dir`. This example **requests a real download**. Complete [JSOC registration](../start/online.md#1-register-your-jsoc-email) first.

```python
import ssc

observations = ssc.download("2023-07-01 11:59:23", data_dir="hmi")
print(len(observations))
```

Give times in UTC with whole seconds. Omit `end` for one slot; when supplied, `end` is exclusive and must follow `start` by a whole number of minutes. Both `cadence` and `harp_tolerance_minutes` are in minutes. Use `export_method="url-tar"` to package each series export as a single temporary tar archive (default `"url"`). Observations without a matching HARP patch are skipped.

**If acquisition fails** a missing address or invalid time range raises `ValueError`, and offline mode raises `RuntimeError`. A `TimeoutError` means the export exceeded the polling limit: check JSOC availability before changing `poll_seconds` or `max_wait_polls`. An incomplete transfer can raise `OSError`.

## load | Read local HMI files

**Returns** a `list[Observation]` matched from existing FITS files using the [local FITS layout](../CONFIGURATION.md#local-fits-files). No model or network is required. Unlike `download`, `plan`, and `run`, optional `start` and `end` filters in `load()` are both **inclusive**.

```python
import ssc

observations = ssc.load("hmi")
print([obs.time for obs in observations])
```

**If files are missing** a `FileNotFoundError` means one or more required file types are absent. For an empty list check the UTC filters, observation times, and `harp_tolerance_minutes`.

## plan | Check a request before running it

**Returns** a `Plan` object with `summary(*, seconds_per_slot=None, benchmark=None)`, `save_config(path)`, and `run()`. Pass the same keyword options as [run](#ssc.run). Calling `summary()` previews slot counts, estimated download size, runtime estimates, and blockers without submitting exports or running inference.

```python
import ssc

request = ssc.plan("2023-07-01 11:59:23", local=True, data_dir="hmi")
preview = request.summary()
print(preview["slots"], preview["blockers"])
```

**If planning fails** unknown keywords raise `TypeError`, and incompatible combinations (`streaming=False` with `local=True`, `quality="strict"`, or `extrapolation=True`) raise `ValueError`. Resolve all `blockers` before calling `request.run()`.

## run | Process a time series and save results

**Returns** a [CatalogIndex](#ssc.CatalogIndex) in streaming mode or a [Catalog](#ssc.Catalog) with `streaming=False`. This example processes one local HMI slot with U-Net. Download the [model weights](../start/install.md#3-download-the-u-net-model) first to avoid downloading during the run.

```python
import ssc

catalog = ssc.run(
    "2023-07-01 11:59:23",
    local=True,
    data_dir="hmi",
    out_dir="july",
    formats=("csv", "sqlite", "png", "fits", "html"),
)
print(catalog.coverage())
print(catalog.failure_table())
```

Streaming keeps one observation in memory at a time and reuses matching completed slots when `resume=True`. Use `formats` for output files, `columns` for measurements, `include_regions` for active-region summary tables (`regions` and `regions_enriched`), `export_method` and `batch_size` for JSOC transport and windowing, `quality` for HMI header screening, and `extrapolation` for experimental potential-field modelling. See [2. Parameters reference](../PARAMETERS.md).

**If a slot fails** SSC emits a `RuntimeWarning` when gaps remain; always inspect `coverage()` and `failure_table()`. With `strict=True` errors propagate immediately. Conflicting saved settings raise `ValueError`: use a fresh `out_dir` or [resume the original request](../STREAMING.md).

## contour | Segment observations in memory

**Returns** a [Catalog](#ssc.Catalog) of numbered active regions. U-Net identifies whole spots and K-means separates eligible umbral cores without saving a catalogue to disk.

```python
import ssc

observations = ssc.load("hmi")
catalog = ssc.contour(observations, device="cpu", strict=True)
print(catalog.noaa_numbers)
```

**If inference fails** use [check_environment](#ssc.check_environment). Missing PyTorch raises `ImportError`, an unavailable CUDA device or missing offline checkpoint raises `RuntimeError`, and an unexpected input shape or checksum mismatch raises `ValueError`. Use `strict=True` when diagnosing skipped regions.

## example | Create an offline practice catalogue

**Returns** a [CatalogIndex](#ssc.CatalogIndex). Generated FITS data and a synthetic intensity mask exercise catalogue handling independently of JSOC and U-Net. Default `formats` is `("csv", "sqlite", "png")`.

```python
import ssc

catalog = ssc.example("first-example", formats=("csv", "sqlite", "html"))
print(len(catalog.spots()), len(catalog.umbrae()))
```

**Expected result** is one whole spot and one umbra. If a changed request raises `ValueError` when resuming, choose a new output directory. See [3. Offline example](../start/offline.md).

## load_config | Reconstruct a saved run

**Returns** a `Plan` without executing it. Use the `run_config.json` saved by [example](#ssc.example) or a previous run. For real HMI replays, also pass `data_dir="hmi"` (and set `ssc.configure(offline=True)` if replaying a JSOC-sourced recipe strictly offline).

```python
import ssc

replay = ssc.load_config("first-example/run_config.json", out_dir="replay")
print(replay.summary()["slots"])
```

**If replay is rejected** check that your SSC version, source digest, and model checkpoint match the saved run. A missing file raises `FileNotFoundError` and incompatible recipes raise `ValueError`. See [6. Reproduce and share](../REPRODUCIBILITY.md).

## clear_model_cache | Release in-memory model references

**Returns** `None`. Clears SSC's in-memory model, tile-blending, and checksum caches in the current process. The downloaded checkpoint remains on disk.

```python
import ssc

ssc.clear_model_cache()
```

**If memory stays allocated** check whether your own code still holds tensor or model references. This call requires no prior setup and is safe on an empty cache.

## open_catalog | Reopen a streaming run

**Returns** a [CatalogIndex](#ssc.CatalogIndex) that includes committed slots from completed or interrupted runs. Create the [offline example](#ssc.example) first.

```python
import ssc

catalog = ssc.open_catalog("first-example")
print(catalog.coverage())
print(catalog.spots(columns=["area_msh"]))
```

**If reopening fails** point to the run directory containing its hidden `.ssc` folder. A missing streaming index raises `FileNotFoundError`, and a legacy or empty index lacking the `coverage` table raises `ValueError`. Standalone CSV, SQLite, or `region.export()` directories cannot be reopened with `open_catalog()`.

## describe | Look up a measurement definition

**Returns** a `str` for one field, or a `dict` of all field definitions when called without arguments.

```python
import ssc

print(ssc.describe("area_msh"))
```

**If a field is unknown** check the spelling suggested by `ValueError` or list available keys with `ssc.describe().keys()`. Consult [3. Data dictionary](../DATA_DICTIONARY.md) for units and interpretation.

## output_columns | Preview exported columns

**Returns** an ordered `list[str]`. Choose `"basic"`, `"magnetic"`, `"morphology"`, `"quality"`, `"all"`, or supply explicit field names. Identifiers and `area_method` are always included.

```python
import ssc

print(ssc.output_columns(["area_msh", "lat_deg"]))
```

**If selection fails** an unknown preset, empty list, or invalid field name raises `ValueError`. Inspect `ssc.output_columns("all")` for all 69 feature columns.

## Catalog | Work with groups in memory

Use [contour](#ssc.contour) (or `run(..., streaming=False)`) for in-memory analysis. `Catalog` supports indexing, iteration, `spots()`, `umbrae()`, `regions()`, `regions_enriched()`, `measure()`, `plot_evolution()`, `extrapolate()`, and `save()`.

```python
import ssc

saved = ssc.open_catalog("first-example")
catalog = ssc.Catalog([saved[0]])
print(catalog.noaa_numbers)
print(catalog.spots()[["noaa", "area_msh"]])
```

Check `len(catalog)` before indexing. Use `strict=True` to propagate measurement exceptions while diagnosing an issue.

## CatalogIndex | Select saved measurements

Use [open_catalog](#ssc.open_catalog) (or `run()`) to obtain a disk-backed index. Filter with `select(noaa=..., time=...)` before calling `spots()`, `umbrae()`, `regions()`, `regions_enriched()`, `measure()`, `export()`, or `extrapolate()`. This example selects NOAA 13354 from [4. Online example](../start/online.md).

```python
import ssc

region = ssc.open_catalog("july").select(noaa=13354)
print(len(region.spots()), len(region.umbrae()))
```

An empty selection can indicate missing coverage. Inspect the full run with `coverage()` and `failure_table()` before drawing conclusions.

## SunspotGroup | Inspect one region and its masks

An indexed group represents one numbered active region at one exposure. `whole_spot_mask` includes umbral pixels; `penumbra_only_mask` covers resolved spots only (excluding both umbral cores and unsplit whole spots).

```python
import ssc

group = ssc.open_catalog("first-example")[0]
print(group.noaa, group.harpnum)
print(group.whole_spot_mask.sum(), group.penumbra_only_mask.sum())
```

An out-of-range index raises `IndexError`. Keep the original FITS files in `data_dir` if you need to plot cutouts or recompute grids and potential fields.

## Observation | Inspect one exposure

An observation joins one continuum image, one magnetogram, and matched HARP patches by UTC time. [Load local HMI files](#ssc.load) to inspect the available regions before processing.

```python
import ssc

for obs in ssc.load("hmi"):
    print(obs.time, len(obs.harps))
```

The observation time is UTC (`DATE-OBS`). See [3. Data dictionary](../DATA_DICTIONARY.md) for the distinction between nominal `T_REC` slots and `DATE-OBS` exposure times.

## HarpPatch | Identify numbered patches

A HARP number identifies an HMI Active Region Patch; its NOAA assignment may be absent (`0`). Check `is_numbered` before selecting active regions for SSC processing.

```python
import ssc

for obs in ssc.load("hmi"):
    print([(p.harpnum, p.noaa) for p in obs.harps if p.is_numbered])
```

A missing bitmap image raises `ValueError` when reading a patch. See [1. Image alignment and HARP membership](../ALIGNMENT.md) for alignment and bitmap-code rules.

## PlotStyle | Change the appearance of figures

Pass a `PlotStyle` to `plan()`, `run()`, `example()`, `Catalog.save()`, `CatalogIndex.export()`, `SunspotGroup.plot()`, `Catalog.plot_full_disk()`, or `CatalogIndex.plot_full_disk()` to customise figure size, DPI, grid spacing, colours, colour maps, and watermarks. Use `style.replace(...)` to derive modified copies.

```python
import ssc

style = ssc.PlotStyle(figsize=(7, 5), png_dpi=150)
request = ssc.plan("2023-07-01 11:59:23", local=True, style=style)
```

During planning an invalid figure size raises `ValueError`, and passing a plain `dict` instead of a `PlotStyle` raises `TypeError`.

## PotentialField | Request experimental field profiles

Pass this options dataclass as `extrapolation` to `plan()` or `run()`, or pass its keyword fields directly to `region.extrapolate(...)`. Calling `region.extrapolate(...)` returns a `Profiles` object with `measure()`, `plot(height_mm=..., component=...)`, `plot_profile(metric)`, and `plot_decay_index()`. Heights are in megametres (Mm) and height `0` is always included for integration. See [4. Magnetic structure and potential fields](../POTENTIAL.md).

```python
import ssc

field = ssc.PotentialField(heights_mm=(0, 1, 5), targets=("region",))
request = ssc.plan("2023-07-01 11:59:23", local=True, extrapolation=field)
```

Non-finite, negative, or non-increasing heights, unknown `targets`/`columns`, non-boolean `save_cube`, or an invalid `device` (`"auto"`, `"cpu"`, `"cuda"`, or `"cuda:N"` only) raise `ValueError`. Creating a plan does not compute the field.
