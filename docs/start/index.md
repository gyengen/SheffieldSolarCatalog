# Install SSC and make your first catalogue

Start with a small, generated image to check your installation. You can then process the real SDO/HMI observation shown on the [homepage](../index.md#observation).

| What you want to do | What you need |
| --- | --- |
| Try SSC offline after installation | Python 3.10 or later. This guide uses Python 3.12. |
| Process existing HMI files | The neural network dependencies, U-Net weights and matched FITS files. A CPU is sufficient. |
| Request HMI data | The same software and a registered email address for the Joint Science Operations Center (JSOC). |

## 1. Create a workspace

Open a terminal in a writable folder. The commands below create a project folder and an isolated Python environment. Use one set of commands for your platform.

**Linux or macOS**

```bash
mkdir ssc-work
cd ssc-work
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
mkdir ssc-work
cd ssc-work
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Keep this terminal open. If you return later, open a terminal in `ssc-work` and repeat only the activation command. The paths in this guide are relative to that folder.

## 2. Install the package

You need Git and an internet connection for this installation. Run these commands in the activated terminal on either platform.

```bash
python --version
git --version
python -m pip install "sheffield-solar-catalog @ git+https://github.com/gyengen/SheffieldSolarCatalog.git@master"
python -c "import ssc; print(ssc.__version__)"
```

The last command prints the installed SSC version. The documentation cycle and the Python package have separate versions. For a repeatable study, replace `master` in both installation commands in this guide with the same full Git commit hash.

## 3. Check the installation

```bash
ssc self-test --offline
```

From Python, the equivalent call is `ssc.self_test(offline=True)` after `import ssc`. The default `ssc.self_test()` can contact JSOC.

Open the `report.html` path printed at the end. **Passed with limitations** is expected on a basic installation. The report lists checks skipped because they need observations, optional packages or hardware. If you see **Failed** or **Incomplete**, expand the first affected module and consult [Troubleshooting](troubleshooting.md).

## 4. Create and inspect a catalogue

Save this Python code in `ssc-work/first_catalogue.py`. Avoid naming the file `ssc.py`, which can hide the installed package.

```python
import ssc

catalog = ssc.example("first-example", formats=("csv", "sqlite", "html"))
print("Whole spots:", len(catalog.spots()))
print("Umbrae:", len(catalog.umbrae()))
print(catalog.verify())
```

Run it from the terminal.

```bash
python first_catalogue.py
```

You should see **one whole spot and one umbra**, with `ok` set to `True` and `gaps` equal to `0`. Open `first-example/report.html` to see the result. The whole spot covers 697 pixels, including 109 umbral pixels. This generated example uses a fixed threshold. It checks the catalogue workflow without testing the trained network.

| File in `first-example/` | What to look for |
| --- | --- |
| `catalog.csv` | Feature measurements. A single spot can have rows for different masks and image channels. |
| `regions.csv` | Counts and totals for the active region. |
| `catalog.sqlite` | The database SSC uses to reopen the catalogue. |
| `catalog_metadata.json` | Measurement definitions, input identities and processing settings. |

## Continue

For an offline walkthrough, [explore the example notebook](../gallery/01_catalogue.ipynb). To process a real observation, follow these pages in order.

1. [Configure data access and processing](../CONFIGURATION.md)
2. [Prepare the U-Net model](../MODEL_RELEASE.md)
3. [Process one HMI observation](../guide/index.md#start-with-one-hmi-observation)

After preparing the model, follow the [complete research workflow](../guide/index.md) to produce and analyse a multi-observation catalogue.

See [all verification options](../TESTING.md) to check a particular suite or use local reference files.
