# 1. Configuration reference

Use `ssc.configure()` to save **your personal defaults across sessions**—such as your JSOC email, compute device, or working directory—so you do not have to pass them to every run. (For per-run job options, see [Parameters reference](PARAMETERS.md).)

## 1. View, set, and reset preferences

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

## 2. All configurable preferences

| Preference | Default | Allowed values | What it does |
| --- | --- | --- | --- |
| `email` | `None` | Valid email string or `None` | Registered JSOC email address for downloading SDO/HMI data. |
| `device` | `"auto"` | `"auto"`, `"cpu"`, `"cuda"`, `"cuda:N"` | Compute device (`"auto"` uses CUDA if available, otherwise CPU). |
| `working_dir` | `"."` | Directory path | Base folder for relative saved paths (`data_dir`, `out_dir`) and verification reports. |
| `data_dir` | `"ssc_data"` | Directory path | Default folder where downloaded or local FITS files are stored. |
| `out_dir` | `"ssc_output"` | Directory path | Default output folder for catalogues and `ssc.open_catalog()`. |
| `model_dir` | `"~/.cache/sheffield-solar-catalog"` | Directory path | Cache folder for the U-Net model weights. |
| `formats` | `["csv", "png"]` | Any non-empty subset of `"csv"`, `"sqlite"`, `"parquet"`, `"fits"`, `"png"`, `"pdf"`, `"html"` | Default export formats for runs. |
| `columns` | `"basic"` | `"basic"`, `"morphology"`, `"magnetic"`, `"quality"`, `"all"`, or a list of column names | Default measurement column preset or explicit field list. |
| `progress` | `True` | `True` or `False` | Show or hide the streaming progress bar. |
| `resume` | `True` | `True` or `False` | Reuse completed observations when re-running in the same `out_dir`. |
| `offline` | `False` | `True` or `False` | Use local data only and block all network downloads (observations and models). |
| `verbose` | `False` | `True` or `False` | Enable detailed SSC logging and verification output. |

## 3. Environment variables and local FITS layout

### Environment variables

You can override saved preferences for the current terminal session using environment variables (useful on shared machines so your email is not saved to disk):

- `JSOC_EMAIL` — overrides `email`
- `SSC_DEVICE` — overrides `device`
- `SSC_MODEL_CACHE_DIR` — overrides `model_dir`
- `SSC_UNET_CHECKPOINT` — points directly to a local `.pth` weights file
- `SSC_CONFIG_FILE` — uses a separate preferences JSON file for a project

### Local FITS files

If you already have HMI FITS files on disk, keep their original JSOC filenames in two subfolders under `data_dir` so `ssc.plan(..., local=True)` can match them automatically:

```text
hmi/
├── obs/    # *.continuum.fits and *.magnetogram.fits
└── harp/   # *.bitmap.fits
```

---

See also: [Parameters reference](PARAMETERS.md) · [Typical setup](guide/setup.md)
