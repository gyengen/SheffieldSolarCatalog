# 1. Typical setup

In most studies, you save your personal defaults once with `ssc.configure()` so you do not have to repeat your JSOC email, folders, or default export formats in every script.

## 1. Save your personal defaults

Call `ssc.configure()` without arguments to inspect your current effective settings (resolved paths with your email masked), or pass keyword arguments to save persistent overrides across sessions:

```python
import ssc

# Inspect your current defaults (email is masked)
print(ssc.configure())

# Save typical study defaults
ssc.configure(
    email="you@example.com",
    device="auto",
    data_dir="hmi",
    formats=("csv", "sqlite", "png", "html"),
    columns="basic",
)
```

Settings resolve in order of precedence: **explicit function arguments > environment variables > saved preferences > built-in defaults** *(except saved `offline=True`, which forces local-only runs)*. To clear a single setting or reset everything back to defaults:

```python
ssc.configure(device=None)   # remove one saved override
ssc.configure(reset=True)    # delete all saved preferences
```

## 2. Shared machines and environment variables

On shared workstations or HPC clusters where you do not want your email saved to disk, set `JSOC_EMAIL` for the current terminal session instead:

- **Linux / macOS (`bash` / `zsh`):** `export JSOC_EMAIL="you@example.com"`
- **Windows Anaconda Prompt (`cmd.exe`):** `set JSOC_EMAIL=you@example.com`
- **Windows PowerShell:** `$env:JSOC_EMAIL="you@example.com"`

For the complete table of all 12 preferences, environment variables, and per-run options, see [1. Configuration reference](../CONFIGURATION.md) and [2. Parameters reference](../PARAMETERS.md) in **Reference**.

---

[Next: 2. Plan and run a time series →](workflow.md)
