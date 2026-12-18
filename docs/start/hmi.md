# Process one HMI observation

SSC pairs an SDO/HMI continuum image with a line-of-sight magnetogram and HMI Active Region Patch (HARP) maps. Start with one nominal slot before committing to a time series.

## Prepare the model

Install the neural dependencies in your SSC environment.

```bash
python -m pip install "sheffield-solar-catalog[nn] @ git+https://github.com/gyengen/SheffieldSolarCatalog.git@master"
```

Download [unet_model.pth](https://github.com/gyengen/SheffieldSolarCatalog/releases/download/models-2026-12-15/unet_model.pth). Set `SSC_UNET_CHECKPOINT` to its absolute path and run `ssc self-test --suite environment`. The [model guide](../MODEL_RELEASE.md) explains the checksum, cache and optional YOLO check. A CPU is supported. A full-disc run is substantially more demanding than the installation check.

## Select the input

For a download, [register with JSOC](http://jsoc.stanford.edu/ajax/register_email.html) and set `JSOC_EMAIL` in your environment. Keep the address out of shared notebooks. You can also [save preferences](../CONFIGURATION.md) privately.

For existing FITS files, place the continuum and magnetogram under `hmi/obs/` and corresponding bitmaps under `hmi/harp/`. Set `local=True` below to avoid a remote export.

## Preview the request

```python
import ssc

request = ssc.plan(
    start="2023-07-01 11:59:23",
    data_dir="hmi",
    out_dir="july",
    formats=("csv", "sqlite", "png", "fits"),
    device="auto",
    local=False,
)
preview = request.summary()
print(preview)
```

SSC takes UTC input. Here 11:59:23 UTC selects the nominal 12:00:00 TAI record. The original continuum exposure began 14.1 seconds earlier. Preserve both times when matching a catalogue.

## Run and inspect

The following step can request files from JSOC. Resolve any blockers in the preview first.

```python
if preview["blockers"]:
    raise RuntimeError(preview["blockers"])
catalog = request.run()
print(catalog.coverage())
print(catalog.failure_table())
print(catalog.verify())
```

A missing exposure and a successfully processed quiet exposure have different scientific meanings. Review coverage before counting spots. Continue to the [measurement workflow](../guide/index.md).
