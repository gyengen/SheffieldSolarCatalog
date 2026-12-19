# Process your first HMI observation

This walkthrough uses the 1 July 2023 observation from the homepage. You will request one time slot, identify sunspots, inspect the resulting catalogue and open an image of NOAA 13354.

![SSC whole-spot outlines in cyan and umbral boundaries in pink on NOAA 13354](../assets/masks.png)

*SDO/HMI continuum in false colour. Cyan outlines mark whole spots and pink outlines mark umbrae. Images courtesy of NASA/SDO and the HMI science team.*

Start in `ssc-work` with your Python environment activated and the [U-Net model](../MODEL_RELEASE.md) ready. The model runs on CPU or CUDA. Full-disc inference may take several minutes on CPU.

## 1. Choose the input

SSC needs a continuum intensity image, a line-of-sight magnetogram and HMI Active Region Patch (HARP) bitmaps. The bitmaps associate detections with numbered active regions.

### Download through JSOC

[Register and configure your email](../CONFIGURATION.md) before requesting data. Keep `local=False` in the script below. SSC submits the exports when you run the plan, saves the FITS files under `hmi/` and processes them. You can skip the local setup.

If you prefer to download first and analyse later, run the following in Python **instead of** using the combined download above. Then use `local=True` in step 2 to avoid another export.

```python
import ssc

observations = ssc.download(start="2023-07-01 11:59:23", data_dir="hmi")
print(len(observations))
```

### Local FITS files

If you already have the observations, set `local=True` in the script. Keep the original filenames. For the [archived reference observation](../science/index.md#reference-observation), the directory layout is as follows.

| Directory under `ssc-work` | Contents for this observation |
| --- | --- |
| `hmi/obs/` | One `*.continuum.fits` and one `*.magnetogram.fits` |
| `hmi/harp/` | 17 `*.bitmap.fits` files, including HARP 9729 |

The number of patches varies by observation. To check the contents before running the model, use the following in the terminal.

```bash
python -c "import ssc; obs = ssc.load('hmi'); print(len(obs))"
```

Expect `1` for a folder containing this single matched observation. Local input avoids a JSOC request. To prevent a model download as well, prepare the checkpoint locally and set `ssc.configure(offline=True)` in Python. This preference persists until you change it.

## 2. Preview and run one slot

SSC accepts UTC. For this date, **11:59:23 UTC** corresponds to the nominal **12:00:00 TAI** record. The continuum exposure began at 11:59:08.900 UTC. The catalogue records the exposure time, so its timestamp differs from the requested slot.

Save the following as `first_hmi.py`. Choose the appropriate value of `local` before running it.

```python
import ssc

request = ssc.plan(
    start="2023-07-01 11:59:23",
    data_dir="hmi",
    out_dir="july",
    local=False,
    formats=("csv", "sqlite", "png", "fits", "html"),
)
preview = request.summary()
print("Slots:", preview["slots"])
print("Device:", preview["device"])
print("JSOC exports:", preview["fresh_exports"])
print("Blockers:", preview["blockers"])
if preview["blockers"]:
    raise RuntimeError(preview["blockers"])

catalog = request.run()
print(catalog.coverage())
print(catalog.failure_table())
print(catalog.verify())
```

```bash
python first_hmi.py
```

To review the plan without starting any transfer or inference, run only the lines above `catalog = request.run()`. For a fresh request expect one slot, three JSOC exports for remote input or zero for local input, and an empty list of blockers. A clean preview cannot guarantee that a remote export will succeed.

## 3. Check the result

Wait for the script to finish. The progress bar can reach 100% while SSC is still writing the report. Read the coverage row first. For this observation, look for `detections`, an empty failure table and a verification result with `ok=True` and `gaps=0`. File integrity and coverage are separate checks. A valid set of saved files can still represent an incomplete request.

If any slots are missing, [check the coverage status](troubleshooting.md#missing-data-or-empty-results) before interpreting the measurements.

## 4. Inspect NOAA 13354

Open `july/report.html` in a browser. To examine the same region in Python, save the following as `inspect_region.py`. This reads the saved catalogue without repeating inference.

```python
import ssc

catalog = ssc.open_catalog("july")
region = catalog.select(noaa=13354)
spots = region.spots(columns=["lat_deg", "lon_deg", "area_msh", "quality_flags"])
umbrae = region.umbrae()
print("Whole spots:", len(spots))
print("Umbrae:", len(umbrae))
print(spots.head())
print(umbrae[["spot_id", "parent_spot_id"]].head())
```

```bash
python inspect_region.py
```

With the 19 archived reference files and released U-Net weights, SSC 0.2.0.dev18 on CPU returned **28 whole spots and 26 umbrae** for NOAA 13354. These counts illustrate the workflow. They do not establish detection accuracy.

A whole spot can contain several umbrae. Use `parent_spot_id` to associate a core with its spot within this exposure and HARP. The whole-spot area already includes its umbrae. Areas in `area_msh` are corrected for viewing geometry and expressed in millionths of a solar hemisphere.

## 5. Use the saved products

Start in `july/`. Under `products/`, open the generated folder shown below as `<id>`. In the PNG directory, look for `13354.H9729.continuum` in the filename to see the region used in step 4.

| Product | Use |
| --- | --- |
| `catalog.csv` and `regions.csv` | Compare feature measurements and regional totals. |
| `catalog.sqlite` | Query tables with SQL. Keep the whole run folder, including the hidden `.ssc` directory, for SSC. |
| `products/<id>/AR2023-07-01/png/` | Inspect the segmentation and magnetic maps visually. |
| `products/<id>/AR2023-07-01/fits/` | Read the prepared cutouts, coordinates and labelled masks for quantitative work. |
| `catalog_metadata.json` and `run_config.json` | Preserve measurement definitions and the processing request. Keep the original FITS inputs for replay. |

Magnetic outputs are experimental. See [measurement definitions](../DATA_DICTIONARY.md) before interpreting a radial field estimate as a physical measurement.

Continue to [Conduct a research workflow](../guide/index.md) or [choose additional output fields](../OUTPUTS.md).
