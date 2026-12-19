# 4. Online example

In this final step, you will download and process a real solar observation from NASA's Solar Dynamics Observatory (SDO/HMI). We use the **1 July 2023** observation featuring active region **NOAA 13354**, which is the same observation shown on the [homepage](../index.md#observation).

## 1. Register your JSOC email

SDO/HMI observations are hosted by Stanford's Joint Science Operations Center (JSOC), which requires a registered email address before it allows automated downloads.

If you have not registered yet, submit your email at [jsoc.stanford.edu](http://jsoc.stanford.edu/ajax/register_email.html) and click the confirmation link in the email they send you.

## 2. Download and process the observation

In your `ssc-work` folder, create a Python script named `first_hmi.py` and paste in the code below, replacing `you@example.com` with your registered JSOC email:

```python
import ssc

# Save your registered JSOC email so SSC can request data exports
ssc.configure(email="you@example.com")

# Plan a single-observation run for 1 July 2023 (12:00 TAI = 11:59:23 UTC)
request = ssc.plan(
    start="2023-07-01 11:59:23",
    data_dir="hmi",
    out_dir="july",
    local=False,
    formats=("csv", "sqlite", "png", "fits", "html"),
)

# Check that the environment, model, and settings have no blockers before running
preview = request.summary()
if preview["blockers"]:
    raise RuntimeError(preview["blockers"])

# Download the FITS files, run U-Net + K-means segmentation, and save the catalogue
catalog = request.run()

# Confirm coverage and file integrity, then inspect active region NOAA 13354
print(catalog.coverage())
print(catalog.verify())

region = catalog.select(noaa=13354)
print(region.spots().head())
print(region.umbrae()[["spot_id", "parent_spot_id"]].head())

# Save a continuum plot of NOAA 13354 with whole-spot and umbral contours
fig = region[0].plot()
fig.savefig("july/noaa13354.png", bbox_inches="tight")
```

Run the script from your activated `ssc` terminal:

```bash
python first_hmi.py
```

Depending on JSOC server load, downloading the continuum image, magnetogram, and active-region (HARP) bitmaps into `hmi/` can take a couple of minutes. SSC then runs the U-Net model to outline whole sunspots, separates darker umbrae using K-means clustering, and writes the resulting catalogue to `july/`.

## 3. Inspect the results

When the script finishes, confirm that `catalog.verify()` reports `ok: True` and `gaps: 0`, then open `july/noaa13354.png` or `july/report.html` in your browser to inspect the detected sunspots, umbrae, and segmentation overlays:

![Whole-spot outlines in cyan and umbral outlines in pink for NOAA 13354](../assets/masks.png)

*NOAA 13354 on 1 July 2023. SDO/HMI data courtesy of NASA/SDO and the HMI science team.*

Keep the `hmi/` and `july/` folders—they are used directly in the [Real HMI examples](../gallery/index.md#real-hmi-observation). From here, you can also continue to the [User guide](../guide/index.md) to process multi-observation time series and customise outputs.
