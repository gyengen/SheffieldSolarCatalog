# Install SSC and make a catalogue

Start with a small, generated observation. You can run this example on a laptop without a GPU, a JSOC account or model weights. Use Python 3.10 or later. The examples below use Python 3.12.

## Install from GitHub

Create a clean environment and install the research preview from the project repository. The command needs Git and an internet connection.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install "sheffield-solar-catalog @ git+https://github.com/gyengen/SheffieldSolarCatalog.git@master"
ssc self-test --offline
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. For a reproducible installation replace `master` with the full commit hash used in your study.

Open the HTML file printed by the last command. A result of **Passed with limitations** means that available checks passed and some were skipped. Expand a module to see the reason. [Read the verification guide](../TESTING.md).

## Create a catalogue offline

Run these lines in Python in a writable directory.

```python
import ssc

catalog = ssc.example("first-example", formats=("csv", "sqlite", "html"))
print(catalog.summary())
print(catalog.spots())
print(catalog.umbrae())
print(catalog.verify())
```

Look in `first-example/` for the CSV, database and HTML report. The generated whole spot occupies **697 pixels**, including one **109-pixel umbra**. The remaining 588 pixels belong to the penumbra. This example uses a fixed intensity threshold in place of the trained whole-spot network.

## Choose a next step

- [Walk through the notebook](../gallery/01_catalogue.ipynb) to inspect images and reproduce a table.
- [Process a real observation](hmi.md) with the trained U-Net.
- [Choose output columns](../OUTPUTS.md) for a specific scientific question.
