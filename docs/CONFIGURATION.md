# 1. Configuration reference

Use `ssc.configure()` to save **your personal defaults across sessions** (such as your JSOC email, compute device, or working directory), so you do not have to pass them to every run. For per-run job options, see [2. Parameters reference](PARAMETERS.md).

## 1. View, set, and reset preferences

```python
import ssc

# View your effective settings (paths are resolved; email is masked)
print(ssc.configure())

# Save persistent defaults
ssc.configure(email="you@example.com", device="cpu", working_dir="~/SolarData")
```

To clear a single setting or reset everything back to defaults:

```python
ssc.configure(device=None)   # remove one saved override
ssc.configure(reset=True)    # delete the saved preferences file
```

Saved preferences are stored in your user configuration directory (`config.json` under the platform config path returned by `platformdirs.user_config_path("ssc")`, or the path set in `SSC_CONFIG_FILE`). Setting `formats` to include `"parquet"` requires `pyarrow` to be installed (`pip install "sheffield-solar-catalog[parquet]"`).

## 2. Precedence rules

When SSC resolves a setting, higher-priority sources override lower ones:

1. **Explicit function argument** passed to `ssc.plan()`, `ssc.run()`, or `ssc.download()`
2. **Environment variable** (listed in Section 4)
3. **Saved preference** in `config.json`
4. **Built-in default**

> **Exception (`offline=True`):** When `offline=True` is saved in preferences, SSC forces `local=True` even if `local=False` is passed explicitly, and blocks all JSOC and model downloads. Reset with `ssc.configure(offline=False)` to resume network access.

## 3. All configurable preferences

| Preference | Built-in default | Allowed values | What it does |
| --- | --- | --- | --- |
| `email` | `None` | Valid email string or `None` | Registered JSOC email address for downloading SDO/HMI data. |
| `device` | `"auto"` | `"auto"`, `"cpu"`, `"cuda"`, `"cuda:N"` | Compute device (`"auto"` uses CUDA if available, otherwise CPU). |
| `working_dir` | `"."` | Directory path | Base folder for resolving relative `data_dir`, `out_dir`, and verification report paths. |
| `data_dir` | `"ssc_data"` | Directory path | Default folder where downloaded or local FITS files are stored. |
| `out_dir` | `"ssc_output"` | Directory path | Default output folder for catalogues and `ssc.open_catalog()`. |
| `model_dir` | `"~/.cache/sheffield-solar-catalog"` | Directory path | Cache folder for the U-Net model weights. |
| `formats` | `["csv", "png"]` | Any non-empty subset of `"csv"`, `"sqlite"`, `"parquet"`, `"fits"`, `"png"`, `"pdf"`, `"html"` | Default export formats for runs (empty `()` is allowed per run in `ssc.plan()`/`ssc.run()`, not in saved preferences). |
| `columns` | `"basic"` | `"basic"`, `"morphology"`, `"magnetic"`, `"quality"`, `"all"`, or a list of column names | Default measurement column preset or explicit field list. |
| `progress` | `True` | `True` or `False` | Show or hide the streaming progress bar (in `ssc.plan()`/`ssc.run()`, `None` auto-detects interactive terminals). |
| `resume` | `True` | `True` or `False` | Reuse completed observations when re-running in the same `out_dir`. |
| `offline` | `False` | `True` or `False` | Force local-only execution and block all network downloads (observations and models). |
| `verbose` | `False` | `True` or `False` | Enable detailed SSC logging and verification output. |

## 4. Environment variables and local FITS layout

### Environment variables

Override preferences or model settings for the current terminal session (useful on shared machines or HPC clusters so your email is not written to disk):

| Variable | What it controls |
| --- | --- |
| `JSOC_EMAIL` | Overrides `email` for JSOC queries. |
| `SSC_DEVICE` | Overrides `device` (`"auto"`, `"cpu"`, `"cuda"`, `"cuda:N"`). |
| `SSC_MODEL_CACHE_DIR` | Overrides `model_dir` (U-Net weight cache folder). |
| `SSC_UNET_CHECKPOINT` | Points directly to a local `.pth` weights file (still SHA-256 verified against `ssc/models.json` unless `SSC_UNET_MODEL_SHA256` is also set). |
| `SSC_UNET_MODEL_URL` | Overrides the download URL for `unet_model.pth` (for trusted HTTPS mirrors). |
| `SSC_UNET_MODEL_SHA256` | Overrides the expected SHA-256 digest when using a custom or mirrored checkpoint. |
| `SSC_CONFIG_FILE` | Selects a separate preferences JSON file for a project or isolated run. |
| `SSC_TEST_DATA` | Points `ssc self-test` and `pytest -m external_hmi` to a local single-slot HMI FITS directory. |
| `SSC_BENCHMARK_DATA` | Points `benchmarks/hmi_preprocessing.py` to a local single-slot HMI FITS directory. |

### Local FITS files

If you already have HMI FITS files on disk, keep their original JSOC filenames in two subfolders under `data_dir` so `ssc.plan(..., local=True)`, `ssc.run(..., local=True)`, and `ssc.load(data_dir)` can match them automatically:

```text
hmi/
├── obs/    # *.continuum.fits and *.magnetogram.fits
└── harp/   # *.bitmap.fits
```

---

See also: [2. Parameters reference](PARAMETERS.md) · [1. Typical setup](guide/setup.md)
