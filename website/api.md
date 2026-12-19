## configure | Inspect or change preferences

**Returns** a `dict` of effective settings with the email masked. Calling without arguments only reads settings. Use `None` to remove one override. Use `reset=True` alone to delete the preferences file.

```python
import ssc

print(ssc.configure())
```

**If settings look wrong** check `JSOC_EMAIL`, `SSC_DEVICE` and `SSC_MODEL_CACHE_DIR` first. They override saved values. Unknown preferences raise `ValueError`. Boolean settings such as `offline` require a real boolean or raise `TypeError`. See [configuration](../CONFIGURATION.md).

## download_model | Download and verify the U-Net weights

**Returns** the local `Path` to `unet_model.pth`. Checks if the checkpoint is already cached and passes SHA-256 verification before downloading.

```python
import ssc

path = ssc.download_model()
print(path)
```

**If the download fails** check your network connection or set `SSC_UNET_CHECKPOINT` to an existing verified file. See [Step 1: Download the U-Net model](../start/install.md#3-download-the-u-net-model).

## check_environment | Check the device and weights

**Returns** a `dict` with `device`, `checkpoint`, `pinned` and `blockers`. This is a local check. It makes no JSOC requests and downloads no weights.

```python
import ssc

check = ssc.check_environment(device="cpu")
print(check["device"], check["blockers"])
```

**If the device is unavailable** inspect `blockers`. Missing PyTorch and unavailable CUDA devices are reported here. A checkpoint marked `download required` still needs network access. See [Step 1: Download the U-Net model](../start/install.md#3-download-the-u-net-model).

## self_test | Run verification and read the outcome

**Returns** a `Report` with a status, counts and an exit code. This example checks the environment offline. Omit `suite` for all suites. An online run can request reference observations.

```python
import ssc

report = ssc.self_test(suite="environment", offline=True)
print(report.status, report.exit_code)
```

**If checks fail** inspect the [verification report](../TESTING.md). Exit code 0 includes passes with skips, 1 indicates failure and 2 means incomplete. An unknown suite or `refresh=True` with offline acquisition raises `ValueError`.

## enable_logging | Show progress messages

**Returns** `None`. Enables the SSC logger in the current Python process. Use this before acquisition or processing to see additional diagnostic messages.

```python
import ssc

ssc.enable_logging("INFO")
```

**If the level is rejected** use an uppercase logging level such as `"INFO"` or `"WARNING"`. An unknown level name raises `ValueError`.

## cite | Get the software citation

**Returns** a `str` for the installed version, or the supplied `version`. Keep the citation with the run configuration.

```python
import ssc

print(ssc.__version__)
print(ssc.cite(format="bibtex"))
```

**If formatting fails** use `"text"` or `"bibtex"`. An unsupported format raises `ValueError`. See [project and citations](../about/index.md) for data attribution.

## download | Request observations from JSOC

**Returns** a time-ordered `list[Observation]` and saves FITS files in `data_dir`. This example **requests a real download**. Complete [JSOC registration](../CONFIGURATION.md) first.

```python
import ssc

observations = ssc.download("2023-07-01 11:59:23", data_dir="hmi")
print(len(observations))
```

Give times in UTC. Omit `end` for one slot. Both `cadence` and the HARP matching tolerance are in minutes. Observations without a matching patch are skipped.

**If acquisition fails** a missing address raises `ValueError` and offline mode raises `RuntimeError`. A `TimeoutError` means the export exceeded the polling limit. Check JSOC availability before changing `poll_seconds` or `max_wait_polls`. An incomplete transfer can raise `OSError`.

## load | Read local HMI files

**Returns** a `list[Observation]` matched from existing FITS files. Use the [HMI directory layout](../CONFIGURATION.md#local-fits-files). No model or network is required.

```python
import ssc

observations = ssc.load("hmi")
print([obs.time for obs in observations])
```

**If files are missing** a `FileNotFoundError` means one or more required file types are absent. For an empty list check the UTC filters, observation times and HARP matching tolerance.

## plan | Check a request before running it

**Returns** a `Plan`. Pass the same options as [run](#ssc.run). Calling `summary()` previews the request without submitting exports or running inference.

```python
import ssc

request = ssc.plan("2023-07-01 11:59:23", local=True, data_dir="hmi")
preview = request.summary()
print(preview["slots"], preview["blockers"])
```

**If planning fails** unknown keywords raise `TypeError` and incompatible combinations such as `local=True` with `streaming=False` raise `ValueError`. Resolve blockers before calling `request.run()`.

## run | Process a time series and save results

**Returns** a [CatalogIndex](catalogues.md#ssc.CatalogIndex) in streaming mode or a [Catalog](catalogues.md#ssc.Catalog) with `streaming=False`. This example processes one local HMI slot with U-Net. Prepare the [checkpoint](../start/install.md#3-download-the-u-net-model) first to avoid a model download.

```python
import ssc

catalog = ssc.run(
    "2023-07-01 11:59:23",
    local=True,
    data_dir="hmi",
    out_dir="july",
    formats=(
        "csv", "sqlite", "png",
        "fits", "html",
    ),
)
print(catalog.coverage())
print(catalog.failure_table())
```

Streaming keeps one observation in memory. By default, matching completed slots in the same folder can be reused. For local in-memory analysis use [load](#ssc.load) and [contour](#ssc.contour). Use `formats` for files and `columns` for measurements.

**If a slot fails** check coverage even when the call returns normally. With `strict=True` processing errors can propagate. A conflicting saved configuration can raise `ValueError`. Use a fresh directory or [resume the original request](../STREAMING.md).

## contour | Segment observations in memory

**Returns** a [Catalog](catalogues.md#ssc.Catalog) of numbered active regions. U-Net identifies whole spots. K-means separates eligible cores. This performs inference without saving a catalogue.

```python
import ssc

observations = ssc.load("hmi")
catalog = ssc.contour(observations, device="cpu", strict=True)
print(catalog.noaa_numbers)
```

**If inference fails** use [check_environment](setup.md#ssc.check_environment). A missing offline checkpoint can raise `RuntimeError`. An unexpected input shape or checksum mismatch can raise `ValueError`. Use `strict=True` when diagnosing skipped regions.

## example | Create an offline practice catalogue

**Returns** a [CatalogIndex](catalogues.md#ssc.CatalogIndex). Generated FITS data and a fixed mask exercise catalogue handling independently of JSOC and U-Net.

```python
import ssc

catalog = ssc.example("first-example", formats=("csv", "sqlite", "html"))
print(len(catalog.spots()), len(catalog.umbrae()))
```

**Expected result** is one spot and one umbra. If a changed request raises `ValueError` when resuming, choose a new output directory. See [3. Offline example](../start/offline.md).

## load_config | Reconstruct a saved run

**Returns** a `Plan` without executing it. Use the configuration saved by [example](#ssc.example) here. For real data, retain the original inputs and model digest.

```python
import ssc

replay = ssc.load_config("first-example/run_config.json", out_dir="replay")
print(replay.summary()["slots"])
```

**If replay is rejected** check that you have the original SSC version and sources. A missing file raises `FileNotFoundError` and incompatible recipes raise `ValueError`. See [reproducibility](../REPRODUCIBILITY.md).

## clear_model_cache | Release in-memory model references

**Returns** `None`. Clears SSC's model, blending-plan and checksum caches in the current process. The checkpoint remains on disk.

```python
import ssc

ssc.clear_model_cache()
```

**If memory stays allocated** check whether your application still holds tensor or model references. This call has no required setup and can run with an empty cache.

## open_catalog | Reopen a streaming run

**Returns** a [CatalogIndex](#ssc.CatalogIndex) that includes committed slots from interrupted runs. Create the [offline example](data.md#ssc.example) first.

```python
import ssc

catalog = ssc.open_catalog("first-example")
print(catalog.coverage())
print(catalog.spots(columns=["area_msh"]))
```

**If reopening fails** point to the run directory, including its hidden `.ssc` folder. A missing streaming index raises `FileNotFoundError`. A standalone CSV or SQLite export does not contain the full run state.

## describe | Look up a measurement definition

**Returns** a `str` for one field, or a `dict` of definitions when called without arguments.

```python
import ssc

print(ssc.describe("area_msh"))
```

**If a field is unknown** check the spelling suggested by `ValueError` or list available fields with `ssc.describe().keys()`. Consult the [data dictionary](../DATA_DICTIONARY.md) for units and interpretation.

## output_columns | Preview exported columns

**Returns** an ordered `list[str]`. Choose `basic`, `magnetic`, `morphology`, `quality`, `all` or supply field names. Identifiers and the area method are retained.

```python
import ssc

print(ssc.output_columns(["area_msh", "lat_deg"]))
```

**If selection fails** an unknown preset, empty list or invalid field raises `ValueError`. Inspect `ssc.output_columns("all")` for available measurement fields.

## Catalog | Work with groups in memory

Use [contour](data.md#ssc.contour) for in-memory analysis. Here a group from the offline example is placed into a small catalogue. The result of `measure()` is a pandas DataFrame. One feature can have several measurement rows.

```python
import ssc

saved = ssc.open_catalog("first-example")
catalog = ssc.Catalog([saved[0]])
print(catalog.noaa_numbers)
```

Check the group count before indexing. An empty catalogue has no first group. Use `strict=True` to propagate measurement exceptions while diagnosing a problem.

## CatalogIndex | Select saved measurements

Use [open_catalog](#ssc.open_catalog) to obtain a disk-backed index. Use `spots()` and `umbrae()` to count features once. This example selects NOAA 13354 from [the HMI walkthrough](../start/online.md).

```python
import ssc

region = ssc.open_catalog("july").select(noaa=13354)
print(len(region.spots()), len(region.umbrae()))
```

An empty selection can mean missing coverage. Inspect the full run with `coverage()` and `failure_table()` before drawing conclusions.

## SunspotGroup | Inspect one region and its masks

An indexed group represents one region at one time. The whole-spot mask includes umbral pixels. The penumbra-only mask excludes them.

```python
import ssc

group = ssc.open_catalog("first-example")[0]
print(group.noaa, group.harpnum)
print(group.whole_spot_mask.sum(), group.penumbra_only_mask.sum())
```

An out-of-range index raises `IndexError`. Keep the original FITS files if you need to reload image data.

## Observation | Inspect one exposure

An observation joins the continuum, magnetogram and patches by time. [Load local HMI files](data.md#ssc.load) to inspect the available regions before processing.

```python
import ssc

for obs in ssc.load("hmi"):
    print(obs.time, len(obs.harps))
```

The observation time is UTC. Check the [nominal slot and exposure time](../start/online.md) if a timestamp appears offset.

## HarpPatch | Identify numbered patches

A HARP number identifies a patch. Its NOAA assignment can be absent. Use the boolean `is_numbered` before selecting an active region.

```python
import ssc

for obs in ssc.load("hmi"):
    print([(p.harpnum, p.noaa) for p in obs.harps if p.is_numbered])
```

A missing bitmap image can raise `ValueError` when reading a patch. Check the [alignment requirements](../ALIGNMENT.md) before interpreting membership.

## PlotStyle | Change the appearance of figures

Pass a `PlotStyle` to a plan to change image size, resolution and contour colours. These settings affect rendering only.

```python
import ssc

style = ssc.PlotStyle(figsize=(7, 5), png_dpi=150)
request = ssc.plan("2023-07-01 11:59:23", local=True, style=style)
```

During planning an invalid figure size raises `ValueError`. A dictionary in place of a `PlotStyle` raises `TypeError`.

## PotentialField | Request experimental field profiles

Pass this option as `extrapolation` on a streaming request. Heights are in megametres. Height zero is included for integration. The model estimates fields above fixed footprints. See [magnetic modelling](../POTENTIAL.md) for assumptions.

```python
import ssc

field = ssc.PotentialField(heights_mm=(0, 1, 5), targets=("region",))
request = ssc.plan("2023-07-01 11:59:23", local=True, extrapolation=field)
```

Non-finite, negative or non-increasing heights raise `ValueError`. Creating a plan does not compute the field.
