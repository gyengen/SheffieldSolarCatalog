# 4. Online example

In this final step, you will download and process a real solar observation from the Helioseismic and Magnetic Imager (HMI) aboard NASA's Solar Dynamics Observatory (SDO). We use the **1 July 2023** observation featuring active region **NOAA 13354**.

## 1. Register your JSOC email

SDO/HMI observations are hosted by Stanford's Joint Science Operations Center (JSOC), which requires a registered email address before it allows automated downloads.

If you have not registered yet, submit your email at [jsoc.stanford.edu](http://jsoc.stanford.edu/ajax/register_email.html) and click the confirmation link in the email they send you.

## 2. Download and process the observation

In your `ssc-work` folder, create a Python script named `first_hmi.py` and paste in the code below, replacing `you@example.com` with your registered JSOC email:

```python
import ssc

# Optional: print download and segmentation progress messages
ssc.enable_logging("INFO")

# Save your registered JSOC email so SSC can request data exports
ssc.configure(email="you@example.com")

# Plan a single-observation run for 1 July 2023 (12:00:00 TAI = 11:59:23 UTC)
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
fig.savefig("noaa13354.png", bbox_inches="tight")
```

> **Note on timestamps and active regions:**
> - **TAI vs. UTC:** JSOC indexes HMI observations on International Atomic Time (TAI), which was 37 seconds ahead of UTC in 2023, so the `12:00:00 TAI` slot is requested in UTC as `"2023-07-01 11:59:23"`. Output tables record the actual continuum exposure start (`DATE-OBS`: `11:59:08.900 UTC`).
> - **HARP scoping:** SSC processes **NOAA-numbered HMI Active Region Patches (HARPs)** only; unnumbered patches are skipped.

Run the script from your activated `ssc` terminal:

```bash
python first_hmi.py
```

JSOC downloads 19 FITS files (~130 MiB: one continuum image, one magnetogram, and 17 HARP bitmaps) into `hmi/`. SSC then runs 16-tile full-disc U-Net inference (typically 1–2 minutes on CPU, a few seconds on GPU), separates darker umbral cores with K-means clustering, and saves the catalogue into `july/`.

## 3. Inspect the results

When the script finishes, confirm that `catalog.verify()` reports `'ok': True` and `'gaps': 0`. For this observation, SSC processes **10 numbered active regions** across the disc, finding **28 whole spots** in NOAA 13354:

- Some smaller or low-contrast spots show `quality_flags = "unsplit"`. They did not meet the 15% relative umbral contrast threshold, so they have whole-spot measurements only.
- In `region.umbrae()`, `parent_spot_id` links each umbral core back to its enclosing `spot_id` in `region.spots()`.
- Note that `unsigned_flux_mx` (included in the default `"basic"` columns) and related flux metrics are derived from line-of-sight magnetograms under the radial-field approximation (`mu >= 0.8` recommended; see [Known issues](../KNOWN_ISSUES.md#geometry-and-magnetic-field-conventions)).

Open `noaa13354.png` (which renders blue whole-spot and white umbral outlines on SunPy's continuum colormap with solar coordinates and colorbar) or `july/report.html` in your browser. Below is a reference contour overlay of NOAA 13354 for comparison:

![Stylised reference overlay of whole-spot outlines in cyan and umbral outlines in pink for NOAA 13354](../assets/masks.png)

*Stylised reference contour overlay for NOAA 13354 on 1 July 2023 (whole spots in cyan, umbrae in pink). `region[0].plot()` uses blue and white outlines with axes and colorbar. SDO/HMI data courtesy of NASA/SDO and the HMI science team.*

Keep the `hmi/` and `july/` folders if you want to explore [potential-field extrapolation](../POTENTIAL.md) on NOAA 13354. From here, continue to the [Research workflow](../guide/index.md) to process multi-observation time series and customise outputs.
