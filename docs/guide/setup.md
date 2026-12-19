# 2. Typical setup

In most studies, you save a few personal defaults once with `ssc.configure()` and pass run-specific options (like the date range and export formats) to `ssc.plan()`.

## 1. Save your personal defaults

Use `ssc.configure()` to store settings you want reused across sessions—for example, your registered JSOC email and compute device:

```python
import ssc

# Inspect your current defaults (email is masked)
print(ssc.configure())

# Save your JSOC email and let SSC pick CUDA if available, otherwise CPU
ssc.configure(email="you@example.com", device="auto")
```

If you are on a shared machine and do not want to save your email to disk, set `JSOC_EMAIL` in your terminal instead (`export JSOC_EMAIL="you@example.com"` on Linux/macOS, or `$env:JSOC_EMAIL="you@example.com"` in PowerShell).

## 2. Customise a run

When planning a run with `ssc.plan()`, you can override any default or choose what to measure and export for that specific job. A typical setup selects:

- **`formats=("csv", "sqlite", "png", "html")`** — tabular exports, a queryable SQLite database, contour figures, and a summary report.
- **`columns="basic"`** — the default measurement preset (or `"morphology"`, `"magnetic"`, `"quality"`, `"all"`).
- **`quality="flag"`** — keeps observations with HMI quality flags and records them in `quality_flags` (use `"strict"` to skip flagged slots).

```python
request = ssc.plan(
    start="2023-07-01 11:59:23",
    end="2023-07-01 14:59:23",
    cadence=60,
    data_dir="hmi",
    out_dir="research-july",
    formats=("csv", "sqlite", "png", "html"),
    columns="basic",
    quality="flag",
)

# Execute the plan and save the catalogue into out_dir ("research-july/")
catalog = request.run()
```

Calling `request.run()` processes the observations and saves the catalogue—tables, figures, HTML report, and internal index—into `research-july/`.

For the complete list of all preferences, optional values, and parameters, see the [Configuration reference](../CONFIGURATION.md) and [Parameters reference](../PARAMETERS.md) in the **Cookbook**.

---

[Next: 3. Inspect, analyse, and export →](analyse.md)
