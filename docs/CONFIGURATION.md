# Set up SSC once

Register a [JSOC export address](http://jsoc.stanford.edu/ajax/register_email.html) before requesting HMI data. Save it on a trusted machine or supply JSOC_EMAIL in the environment. Saving an address does not register it at Stanford.

~~~python
import ssc

ssc.configure(email="researcher@example.org", working_dir="~/SolarData", device="auto")
report = ssc.self_test()
print(report.status, report.html_path)
~~~

Verification reuses a verified July 2023 slot under `working_dir/ssc_verification/reference` when available. Use `ssc.self_test(refresh=True)` to request a fresh JSOC export. Use `ssc.self_test(offline=True)` for a check without network access. See the [verification guide](../TESTING.md) for local FITS and single-suite runs. Verification does not install a trained network or guarantee its availability. Check `ssc.check_environment()` before processing observations.

## Inspect and change preferences

~~~python
print(ssc.configure())                # Effective settings with the email masked
ssc.configure(device="cpu")           # Keep other saved settings
ssc.configure(device=None)            # Remove one preference
ssc.configure(reset=True)             # Delete only the user preferences file
~~~

SSC stores JSON in the user configuration directory chosen by platformdirs for the app named `ssc`. This is normally `~/.config/ssc/config.json` on Linux, `~/Library/Application Support/ssc/config.json` on macOS and the ssc folder in Local AppData on Windows. Set `SSC_CONFIG_FILE` to select a separate file for a project or a job. Reset leaves environment variables, catalogues, models and observations untouched.

The email is stored as plain text in a private file. On a shared computer, prefer the environment variable. The address is sent to JSOC through the installed DRMS client for registration checks and exports. SSC omits it from reports and portable run recipes. Review local paths and hardware information before sharing diagnostics.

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

Saved relative directories resolve under the configured working directory. Explicit relative paths follow the calling process's working directory. SSC never changes that directory. A saved offline policy prevents network transfers by normal processing, including replay. For verification, `offline=False` allows online access when no local input or verified cache is available.

Scientific parameters remain part of the processing request. `ssc.load_config()` reconstructs a recorded scientific plan. Exact replay requires the original SSC version and source digest.
