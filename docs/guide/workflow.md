# 2. Plan and run a time series

A typical research study tracks an active region across multiple observations. In SSC, you first **plan** the request to check settings and storage estimates without starting downloads, and then **run** it to build a disk-backed streaming catalogue.

## 1. Define and preview the request

Request timestamps in SSC are **UTC** with whole seconds, `end` is **exclusive**, and `end - start` must be a whole number of minutes. Because JSOC indexes HMI on TAI (37 seconds ahead of UTC in 2023), the `12:00`, `13:00`, and `14:00 TAI` slots on 1 July 2023 correspond to `11:59:23`, `12:59:23`, and `13:59:23 UTC`.

Create `research_workflow.py` in your workspace:

```python
import ssc

# Optional: print download and segmentation progress messages
ssc.enable_logging("INFO")

request = ssc.plan(
    start="2023-07-01 11:59:23",
    end="2023-07-01 14:59:23",
    cadence=60,
    data_dir="hmi",
    out_dir="research-july",
    local=False,
    formats=("csv", "sqlite", "png", "html"),
    columns="basic",
    quality="flag",
    progress=True,
)

preview = request.summary()
print("Slots:", preview["slots"])
print("Estimated raw MiB:", preview["estimated_new_raw_MiB"])
print("Estimated output MiB:", preview["estimated_new_output_MiB"])
print("Blockers:", preview["blockers"])
if preview["blockers"]:
    raise RuntimeError(preview["blockers"])
```

Key options in this request:

- **`formats`** selects the exported files (tables, SQLite database, contour figures, and HTML report).
- **`columns="basic"`** selects the 13-column default preset (including experimental `unsigned_flux_mx`; the streaming index still stores all 69 columns internally).
- **`quality="flag"`** retains observations with nonzero HMI `QUALITY` or `ARM_QUAL` FITS headers and records those warnings in `catalog.coverage()["flags"]` *(distinct from per-feature `quality_flags` in spot tables; pass `quality="strict"` to reject flagged exposures)*.

For all run options (including optional potential-field extrapolation), see [2. Parameters reference](../PARAMETERS.md).

Calling `request.summary()` performs local checks only—it does not download FITS files or run inference. Inspect the printed fields before starting a long run:

- **`slots`** — the number of requested timestamps (`start + i × cadence`, `3` here).
- **`estimated_new_raw_MiB`** and **`estimated_new_output_MiB`** — approximate disk space needed for FITS inputs and exported products.
- **`blockers`** — any missing prerequisites (such as a missing JSOC email or local data directory). An empty list (`[]`) means you are ready to run.

> **Already have FITS files on disk?** Set `local=True` and point `data_dir` to the folder containing your `obs/` and `harp/` subdirectories. See [1. Configuration reference](../CONFIGURATION.md#local-fits-files) for the exact layout.

## 2. Run the catalogue

Once `preview["blockers"]` is empty, append the following lines to `research_workflow.py` and run `python research_workflow.py`:

```python
catalog = request.run()
print(catalog.summary())
```

SSC acquires the continuum images, magnetograms, and HARP bitmaps for each slot, segments all NOAA-numbered active regions using U-Net and 15% relative-contrast K-means, computes the measurements, and commits each slot incrementally to `research-july/`.

Wait until the run finishes, including final report generation. If a long run is interrupted, repeat the exact same request to resume from the last completed observation—see [5. Long runs and recovery](../STREAMING.md).

## 3. Check the completed catalogue

Before inspecting the images or analysing the measurements, check the requested observation coverage, any failed slots and the integrity of the saved files:

```python
print(catalog.coverage())
print(catalog.failure_table())
print(catalog.verify())
```

Check for `'ok': True` and `'gaps': 0` in the verification result for a complete run. A missing observation is not a detection of zero sunspots. Investigate gaps or failed slots before interpreting a sequence; see [5. Long runs and recovery](../STREAMING.md). File integrity does not establish that the segmentation is scientifically correct.

Keep both `research-july/` (the catalogue and saved labels) and `hmi/` (the original FITS files). In Step 3 you will reopen the catalogue and examine the images, segmentation and corresponding measurements. No new download or inference is needed.

---

[Next: 3. Inspect the segmentation →](segmentation.md)
