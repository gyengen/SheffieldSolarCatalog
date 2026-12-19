# Configure data access and processing

Start in the activated environment from [Install SSC](start/index.md). The basic example needs no saved configuration. For a real observation, choose how to obtain the FITS files.

## 1. Choose a data source

**Already have the files?** Skip registration and continue to the device settings. See [local FITS files](#local-fits-files) for the directory layout.

**Need a download?** [Register your email with JSOC](http://jsoc.stanford.edu/ajax/register_email.html) and complete the confirmation from Stanford. SSC cannot register the address for you. The address is sent to JSOC for registration checks and exports.

Choose one of the following methods. Avoid putting an address in a shared script, notebook or repository.

### Use this terminal only

**Linux or macOS**

```bash
read -r JSOC_EMAIL && export JSOC_EMAIL
```

Run the command, type the registered address on the blank line and press Enter. The address is available to programs launched from this shell.

**Windows PowerShell**

```powershell
$env:JSOC_EMAIL = Read-Host "Registered JSOC email"
```

### Save the address on a private computer

Run `python` in the terminal and enter the following in the Python interpreter. This saves the address as plain text in your user settings. Use the terminal-only method on a shared machine.

```python
import ssc

ssc.configure(email=input("Registered JSOC email: ").strip())
print(ssc.configure())
```

The displayed address is masked. Use `exit()` to return to the terminal. If the address is already saved, you can skip this step on later runs.

### Local FITS files

Keep the original filenames in `hmi/obs/` (continuum and magnetogram) and `hmi/harp/` (bitmap files). The July reference has one image pair and 17 bitmaps, including HARP 9729. Check with `python -c "import ssc; print(len(ssc.load('hmi')))"`; expect one matched observation for the reference. For fully offline operation prepare the checkpoint locally and set `ssc.configure(offline=True)`. This preference persists. Alternatively download separately with `ssc.download(start="2023-07-01 11:59:23", data_dir="hmi")` before using `local=True` in the [User guide](guide/index.md).

## 2. Choose a device and working folder

The default `auto` selects CUDA when available and otherwise uses the CPU. You can keep the defaults throughout this tutorial. To inspect them, run this in the terminal.

```bash
python -c "import ssc; print(ssc.configure())"
```

For a persistent change, run this example in Python on a machine where you want CPU processing and a dedicated working directory.

```python
import ssc

ssc.configure(device="cpu", working_dir="~/SolarData")
print(ssc.configure())
```

The working directory supplies defaults for saved relative paths. An explicit path such as `out_dir="july"` still resolves under the directory from which you run Python. SSC does not change that directory.

## 3. Decide whether to test JSOC

The [offline check](start/verify.md#2-run-the-offline-self-test) does not contact JSOC. If you want to check the connection separately, run the following in the terminal. This optional check can download 19 reference FITS files. You can skip it and use the HMI walkthrough for your first download.

```bash
ssc self-test --suite acquisition
```

Verification can reuse a verified reference under `working_dir/ssc_verification/reference`. Add `--refresh` to request a fresh export. The verification cache and the tutorial's `hmi` folder are separate. See [verification options](../TESTING.md) and [JSOC troubleshooting](start/troubleshooting.md#jsoc-access).

**Next step** [Prepare the U-Net model](MODEL_RELEASE.md).

## Inspect and change preferences

Use these calls independently in Python after `import ssc`.

| Task | Python call |
| --- | --- |
| Check effective settings with the address masked | `print(ssc.configure())` |
| Remove a saved device override | `ssc.configure(device=None)` |
| Remove the saved email | `ssc.configure(email=None)` |
| Delete all saved preferences | `ssc.configure(reset=True)` |

SSC stores JSON in the user configuration directory chosen by platformdirs for the app named `ssc`. This is normally `~/.config/ssc/config.json` on Linux, `~/Library/Application Support/ssc/config.json` on macOS and the ssc folder in Local AppData on Windows. Set `SSC_CONFIG_FILE` to select a separate file for a project or a job. Reset leaves environment variables, catalogues, models and observations untouched.

The email is stored as plain text in a private file. On a shared computer, prefer the environment variable. SSC omits it from reports and portable run recipes. Review local paths and hardware information before sharing diagnostics.

| Preference | Default | Effect |
|---|---|---|
| email | Unset | Registered JSOC address |
| device | auto | Use CUDA if available, otherwise CPU. Accepts cpu, cuda or cuda:N |
| working_dir | Current directory | Base for relative saved paths and verification reports |
| data_dir | ssc_data | Raw observation and HARP directories |
| out_dir | ssc_output | Catalogue output and default reopening location |
| model_dir | ~/.cache/sheffield-solar-catalog | U-Net checkpoint cache |
| formats | csv, png | Default run and catalogue export formats |
| columns | basic | Measurement preset or list of existing columns |
| progress | True | Show streaming progress |
| resume | True | Reuse compatible committed observations |
| offline | False | Use local observations and block new observation and model downloads |
| verbose | False | Enable SSC logging and print individual verification outcomes |

Explicit call arguments take priority over environment variables, saved settings and built-in defaults, in that order. Supported environment overrides are `JSOC_EMAIL`, `SSC_DEVICE` and `SSC_MODEL_CACHE_DIR`. `SSC_UNET_CHECKPOINT` selects a specific file ahead of the model cache. Passing `device="cpu"` to one run leaves the saved preference unchanged.

A saved offline policy prevents network transfers by normal processing, including replay. For verification, `offline=False` allows online access when no local input or verified cache is available.

Scientific parameters remain part of the processing request. `ssc.load_config()` reconstructs a recorded scientific plan. Exact replay requires the original SSC version and source digest.
