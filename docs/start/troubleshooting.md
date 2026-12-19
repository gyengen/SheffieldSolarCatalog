# Troubleshooting your first run

First identify which step failed. Installation, model loading, JSOC access and catalogue verification have separate checks. Use the one that matches your symptom.

## Installation

| Symptom | What to do |
| --- | --- |
| `python` or `ssc` is missing | Return to `ssc-work` and activate the Conda environment from [Step 1](install.md#1-create-a-workspace-and-conda-environment). Run `python -m pip show sheffield-solar-catalog` to check which environment contains SSC. |
| Git cannot be found | Install Git and reopen the terminal. Check `git --version` before retrying the GitHub installation. |
| Python or a build dependency is too old | Check `python --version`. Create a fresh Python 3.12 Conda environment and update pip with `python -m pip install --upgrade pip`. |
| Import works but SSC functions are missing | Run `python -c "import ssc; print(ssc.__file__)"`. Rename any local `ssc.py` or `ssc` folder that shadows the package. |
| `Passed with limitations` | Open the HTML verification report. Check whether the skipped capabilities matter for your planned run. |

If PowerShell blocks activation, you can use `.\.venv\Scripts\python.exe` and `.\.venv\Scripts\ssc.exe` directly from `ssc-work` in place of `python` and `ssc`.

## JSOC access

A JSOC export needs a registered address and a working connection to Stanford. The following command shows the effective configuration with the address masked.

```bash
python -c "import ssc; print(ssc.configure())"
```

- **Missing or unregistered email.** Complete [registration and configuration](../CONFIGURATION.md#3-environment-variables-and-local-fits-layout) in the same terminal. An environment variable overrides a saved address.
- **Offline mode is enabled.** To resume network access, run `python -c "import ssc; ssc.configure(offline=False)"`. This changes your saved settings. Leave offline mode enabled if you intend to use only local data.
- **DNS error, timeout or incomplete export.** Check connectivity and JSOC availability before requesting another export. If you already have matched FITS files, use the [local route](../CONFIGURATION.md#local-fits-files).
- **Acquisition checks skipped.** An offline test skips acquisition. A verified cache can also avoid a new request. To test a fresh export, run `ssc self-test --suite acquisition --refresh` with network access and no local test directory selected.

## Model and device

Run `ssc doctor` from the activated terminal.

| Symptom | What to do |
| --- | --- |
| `Install SSC with the nn extra` | Follow [neural installation](../MODEL_RELEASE.md#1-install-the-neural-dependencies). Verify that `import torch` works in this environment. |
| No compatible PyTorch distribution | Check the Python version, operating system and processor architecture. The base example can run without PyTorch. Real HMI segmentation requires a compatible PyTorch build even on CPU. |
| `Requested PyTorch device unavailable` | Try `ssc doctor --device cpu`. If that succeeds, add `device="cpu"` to `ssc.plan()` for this run. |
| `download required` | With network access, allow the first run to download the weights. For offline use, [select a local checkpoint](../MODEL_RELEASE.md#2-choose-how-to-obtain-the-weights). |
| SHA-256 mismatch | Check which file `SSC_UNET_CHECKPOINT` selects. Obtain a fresh copy of the registered weights and check the digest again. Keep checksum verification enabled. |

A successful local environment check does not test a remote download. If a GPU runs out of memory, try the CPU on a machine with enough system memory for full-resolution processing.

## Missing data or empty results

If you supplied files, check that `hmi/obs/` and `hmi/harp/` contain the original filenames and matching times. Verify that you entered the requested time in UTC. Use `catalog.coverage()` and `catalog.failure_table()` before interpreting an empty spot table.

| Coverage status | Interpretation |
| --- | --- |
| `missing_continuum`, `missing_magnetogram` or `missing_harp` | SSC could not match the required inputs to the requested slot. |
| `no_numbered_harp` | The available patches have no NOAA number for SSC to process. |
| `no_spots` | SSC processed a numbered region and retained no detections. |
| `rejected_quality` or `failed` | Read the stage, reason and flags before retrying. |

If you see `cannot lock ... for writing`, check whether another run is still saving results in that folder. Wait for it to exit before retrying. Use separate output folders for simultaneous runs.

If your settings differ from an existing catalogue, use a new output folder for the changed run. See [recovery and resume](../STREAMING.md) for interrupted runs and the [data dictionary](../DATA_DICTIONARY.md#sampling-and-coverage) for all statuses.

## Get help

When [reporting an issue](https://github.com/gyengen/SheffieldSolarCatalog/issues), include your SSC and Python versions, operating system, the failing step and a minimal example. Remove addresses, private paths and credentials from diagnostic output.
