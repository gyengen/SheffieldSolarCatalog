# 1. Typical setup

In most studies, you save a few personal defaults once with `ssc.configure()` and pass run-specific options (like the date range and export formats) when planning a run in the next step.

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

## 2. Common per-run options

When planning a time series in Step 2, a typical setup uses:

- **`formats=("csv", "sqlite", "png", "html")`** — tabular exports, a queryable SQLite database, contour figures, and a summary report.
- **`columns="basic"`** — the default measurement preset (or `"morphology"`, `"magnetic"`, `"quality"`, `"all"`).
- **`quality="flag"`** — keeps observations with HMI quality flags and records them in `quality_flags` (use `"strict"` to skip flagged slots).

For the complete list of all preferences, optional values, and parameters, see the [Configuration reference](../CONFIGURATION.md) and [Parameters reference](../PARAMETERS.md) in the **Cookbook**.

---

[Next: 2. Plan and run a time series →](workflow.md)
