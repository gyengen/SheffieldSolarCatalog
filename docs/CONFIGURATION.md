# 2. Configure preferences

Use `ssc.configure()` to save **your personal defaults across sessions**—such as your JSOC email, compute device, or working directory—so you do not have to pass them to every run. (For options that control a specific scientific job, such as date range or quality policy, see [Parameters and options](PARAMETERS.md).)

## 1. How to view, set, and reset preferences

Call `ssc.configure()` in Python:

```python
import ssc

# View your current settings (email is masked)
print(ssc.configure())

# Save persistent defaults
ssc.configure(email="you@example.com", device="cpu", working_dir="~/SolarData")
```

To clear a single setting or reset everything back to defaults:

```python
ssc.configure(device=None)   # remove one saved override
ssc.configure(reset=True)    # delete all saved preferences
```

## 2. What you can configure

| Preference | Default | What it does |
| --- | --- | --- |
| `email` | `None` | Registered JSOC email address for downloading SDO/HMI data. |
| `device` | `"auto"` | Compute device: `"auto"` (uses CUDA if available, otherwise CPU), `"cpu"`, `"cuda"`, or `"cuda:N"`. |
| `working_dir` | `"."` | Base folder for relative saved paths (`data_dir`, `out_dir`) and verification reports. |
| `data_dir` | `"ssc_data"` | Default folder where downloaded or local FITS files are stored. |
| `out_dir` | `"ssc_output"` | Default output folder for catalogues and `ssc.open_catalog()`. |
| `model_dir` | `"~/.cache/sheffield-solar-catalog"` | Cache folder for the U-Net model weights. |
| `formats` | `["csv", "png"]` | Default export formats for runs. |
| `columns` | `"basic"` | Default measurement column preset or list of column names. |
| `progress` | `True` | Show or hide the streaming progress bar. |
| `resume` | `True` | Reuse completed observations when re-running in the same `out_dir`. |
| `offline` | `False` | Use local data only and block all network downloads (observations and models). |
| `verbose` | `False` | Enable detailed SSC logging and verification output. |

## 3. Environment variables and local FITS layout

### Environment variables

You can override saved preferences for the current terminal session using environment variables (useful on shared machines so your email is not saved to disk):

- `JSOC_EMAIL` — overrides `email`
- `SSC_DEVICE` — overrides `device`
- `SSC_MODEL_CACHE_DIR` — overrides `model_dir`
- `SSC_UNET_CHECKPOINT` — points directly to a local `.pth` weights file
- `SSC_CONFIG_FILE` — uses a separate preferences JSON file for a project

### Local FITS files

If you already have HMI FITS files on disk, keep their original JSOC filenames in two subfolders under `data_dir`:

```text
hmi/
├── obs/    # *.continuum.fits and *.magnetogram.fits
└── harp/   # *.bitmap.fits
```

You can verify that SSC matches the pairs using `ssc.load("hmi")`, or pre-download a range with `ssc.download(start="2023-07-01 11:59:23", data_dir="hmi")` before running `ssc.plan(..., local=True)`.

---

[Next: 3. Parameters and options →](PARAMETERS.md)
