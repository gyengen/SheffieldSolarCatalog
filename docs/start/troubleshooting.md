# Troubleshooting your first run

First identify which step failed. Installation, model loading, JSOC access, and catalogue verification have separate checks. Use the section below that matches your symptom.

## Installation

| Symptom | What to do |
| --- | --- |
| `python` or `ssc` is missing | Return to `ssc-work` and activate the Conda environment from [Step 1](install.md#1-create-a-workspace-and-conda-environment). Run `python -m pip show sheffield-solar-catalog` to check which environment contains SSC. |
| Git cannot be found | Install Git and reopen the terminal. Check `git --version` before retrying the GitHub installation. |
| Python or a build dependency is too old | Check `python --version` (Python 3.10+ required). Create a fresh Python 3.12 Conda environment and update pip with `python -m pip install --upgrade pip`. |
| Import works, but SSC functions are missing | Check `ssc.__file__` in Python (`import ssc; print(ssc.__file__)`). Rename any local `ssc.py` or `ssc/` folder that shadows the installed package. |
| `Passed with limitations` | Open `report.html` in `ssc_verification/`. Check whether the skipped capabilities (JSOC, CUDA, Parquet, or external HMI) matter for your planned run. |

## JSOC access

A JSOC export needs a registered, confirmed email address and a working connection to Stanford. Check your effective configuration (with the address masked) in Python:

```python
import ssc

print(ssc.configure())
```

- **Missing, placeholder, or unconfirmed email.** Register your real email at [jsoc.stanford.edu](http://jsoc.stanford.edu/ajax/register_email.html) and click the confirmation link (see [Step 4: Register your JSOC email](online.md#1-register-your-jsoc-email)), then save it with `ssc.configure(email="...")` or set `JSOC_EMAIL`. Note that an unconfirmed email passes `request.summary()` and only fails when `request.run()` submits the export.
- **Offline mode is enabled.** To resume network access, run `ssc.configure(offline=False)` in Python. Saved `offline=True` blocks JSOC even when `local=False` is passed explicitly.
- **Invalid time range (`end must follow start by a whole number of minutes` or `whole seconds`).** Give `start` and `end` in UTC with whole seconds (no microseconds) and ensure `end - start` is an exact whole number of minutes (for example, `"11:59:23"` to `"14:59:23"`).
- **DNS error, timeout, or incomplete export.** Check connectivity and JSOC availability before retrying. If you already have matched FITS files on disk, use the [local FITS layout](../CONFIGURATION.md#local-fits-files).
- **Acquisition checks skipped.** An offline test or a valid local reference cache skips live downloads. To test a fresh export, run `ssc self-test --suite acquisition --refresh` with network access and no `--data-dir` / `SSC_TEST_DATA` set.

## Model and device

Run `ssc doctor` from the activated terminal:

| Symptom | What to do |
| --- | --- |
| `Install SSC with the nn extra` | Follow [Step 1: Install SSC](install.md#2-install-ssc) and verify `import torch` works in this Conda environment. |
| No compatible PyTorch distribution | Check your Python version, OS, and CPU architecture. The offline synthetic example runs without PyTorch, but real HMI segmentation requires PyTorch even on CPU. |
| `Requested PyTorch device unavailable` | Try `ssc doctor --device cpu`. If that succeeds, pass `device="cpu"` to `ssc.plan()` or `ssc.configure(device="cpu")`. |
| `download required` | Run `ssc download-model` from [Step 1](install.md#3-download-the-u-net-model) (or set `SSC_UNET_CHECKPOINT` to an existing local file). |
| `SHA-256 mismatch` | If `SSC_UNET_CHECKPOINT` is set, verify which file it points to (custom checkpoints also require `SSC_UNET_MODEL_SHA256`). If using the default cache (`~/.cache/sheffield-solar-catalog/unet_model.pth`), delete the corrupted file and re-run `ssc download-model`. |

A successful `ssc doctor` check is local only and does not test remote downloads. If a GPU runs out of memory during inference, switch to `device="cpu"` on a machine with sufficient system RAM.

## Missing data, locks, or resume errors

If you supplied local files, check that `hmi/obs/` and `hmi/harp/` keep their original JSOC filenames and matching UTC times. Always inspect `catalog.coverage()` and `catalog.failure_table()` before interpreting an empty spot table:

| Coverage status | Interpretation |
| --- | --- |
| `missing_continuum`, `missing_magnetogram`, or `missing_harp` | SSC could not match the required inputs to the requested slot. |
| `no_numbered_harp` | Available HARP patches had no NOAA active-region number for SSC to process. |
| `no_spots` | SSC processed a numbered region and retained no detections. |
| `rejected_quality` or `failed` | Inspect `stage`, `reason`, and `flags` before retrying. |

- **`cannot lock ... for writing`:** Another SSC process is currently writing to that output directory. Wait for it to exit, or use separate `out_dir` folders for concurrent runs.
- **`Cannot resume with different ...` / `Resume settings differ in ...`:** Scientific settings (such as time range, cadence, `quality`, or model weights) differ from the existing catalogue in `out_dir`. Use a new `out_dir`, pass `resume=False` to write a separate `run-<id>` subfolder, or resume with the original settings (see [5. Long runs and recovery](../STREAMING.md)).

See [3. Data dictionary](../DATA_DICTIONARY.md#sampling-and-coverage) for all coverage statuses.

## Get help

When [reporting an issue](https://github.com/gyengen/SheffieldSolarCatalog/issues), include your SSC and Python versions, operating system, the failing step, and a minimal reproducer. Remove personal email addresses, private paths, and credentials from diagnostic output.
