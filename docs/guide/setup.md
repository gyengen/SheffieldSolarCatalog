# 1. Typical setup

In most studies, you save your personal defaults once with `ssc.configure()` so you do not have to repeat them in every script.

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

For the full list of all configurable preferences and environment overrides, see the [Configuration reference](../CONFIGURATION.md) in the **API reference**.

---

[Next: 2. Plan and run a time series →](workflow.md)
