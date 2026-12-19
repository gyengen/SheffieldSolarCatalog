# 2. Plan and run a time series

A typical research study tracks an active region across multiple observations. In SSC, you first **plan** the request to check settings and storage estimates without starting downloads, and then **run** it to build a disk-backed catalogue.

## 1. Define and preview the request

All timestamps in SSC are **UTC**, and the `end` time is **exclusive**. In the example below, we request three hourly observations on 1 July 2023 (11:59, 12:59, and 13:59 UTC) and ask for CSV, SQLite, PNG, and HTML outputs.

Save this as `research_workflow.py` in your workspace (or run it interactively):

```python
import ssc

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
print(preview)
if preview["blockers"]:
    raise RuntimeError(preview["blockers"])
```

Here, `formats` selects the exported files (tables, SQLite database, contour figures, and HTML report), `columns="basic"` selects the default measurement preset, and `quality="flag"` retains observations with HMI quality warnings while recording them in `quality_flags` (for all other run options, see the [Parameters reference](../PARAMETERS.md) in the **API reference**).

Calling `request.summary()` performs local checks only—it does not download FITS files or run inference. Inspect the printed dictionary before starting a long run:

- **`slots`** — the number of observations that will be requested (`3` here).
- **`estimated_new_raw_MiB`** and **`estimated_new_output_MiB`** — approximate disk space needed for FITS inputs and exported products.
- **`blockers`** — a list of any missing prerequisites (such as a missing JSOC email or local data directory). An empty list (`[]`) means you are ready to run.

> **Already have FITS files on disk?** Set `local=True` and point `data_dir` to the folder containing your `obs/` and `harp/` subdirectories. See [Configure preferences](../CONFIGURATION.md#local-fits-files) for the exact layout.

## 2. Run the catalogue

Once `preview["blockers"]` is empty, execute the plan:

```python
catalog = request.run()
```

SSC acquires the continuum images, magnetograms, and HARP bitmaps for each slot, runs U-Net whole-spot segmentation and K-means umbra separation, computes the requested measurements, and writes the outputs incrementally to `research-july/`.

Wait until the run finishes, including final report generation. If a long run is interrupted, you can repeat the exact same request to resume from the last completed observation—see [Long runs and recovery](../STREAMING.md).

---

[Next: 3. Inspect, analyse, and export →](analyse.md)
