# Sheffield Solar Catalog

**Under development · 0.2.0.dev19 · Python 3.10 or later**

[Project website](https://gyengen.github.io/SheffieldSolarCatalog/) · [Get started](https://gyengen.github.io/SheffieldSolarCatalog/start/) · [Examples](https://gyengen.github.io/SheffieldSolarCatalog/gallery/) · [API reference](https://gyengen.github.io/SheffieldSolarCatalog/api/setup/) · [Verification](VERIFICATION.md)

SSC turns matched SDO/HMI continuum images, line-of-sight magnetograms and HARP bitmaps into active-region figures, labelled cutouts and sunspot measurements. A single-channel U-Net predicts the whole spot. K-means identifies candidate umbrae where the darker cluster averages at least 15% below the brighter cluster in the same spot. Magnetic measurements use a radial-field approximation and are **experimental**.

**Real observations.** Install the neural dependencies. The first inference can download the registered U-Net weights. For offline use set `SSC_UNET_CHECKPOINT` to a verified local copy. SSC verifies the SHA-256 stored in [models.json](ssc/models.json). The [model release](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/models-2026-12-15) supplies both checkpoints. See [installation and optional YOLO coverage check](docs/MODEL_RELEASE.md). Independent scientific validation is pending.

**Verify your installation.** Run `ssc self-test --offline` for a local report without a Git checkout. Run `ssc self-test` to use a verified reference cache or request a JSOC export. Use `ssc self-test --refresh` to repeat live checks. With PyTorch and local weights, verification also runs a small U-Net inference check. See the [seven suites](tests/README.md) and [verification results](VERIFICATION.md).

## Licence

The [SSC core](LICENSE) is © 2026 Norbert G. Gyenge and licensed under **BSD-2-Clause**. You may use, modify and redistribute the core, including commercially, subject to the notice requirements in the licence.

The model implementations, trained weights, third-party code and observational data have separate terms. Check the [component guide](docs/about/licensing.md) and [third-party notices](THIRD_PARTY_NOTICES.md) before redistribution. Please [cite SSC](CITATION.cff) when publishing research.

## Configure and verify

```python
import ssc

ssc.configure(email="researcher@example.org", device="auto", working_dir="SolarData")
report = ssc.self_test()
print(report.status, report.html_path)
```

Replace the example address with your [registered JSOC email](http://jsoc.stanford.edu/ajax/register_email.html). The address is stored locally in plain text. On shared systems use `JSOC_EMAIL` instead. Missing registration blocks dependent HMI checks while independent suites continue. [Preferences, overrides and reset](docs/CONFIGURATION.md)

**HARP membership since dev10.** SSC selects bitmap codes 33 and 34 before labelling spots. This excludes strong-field pixels outside the patch. On the [reference observation](docs/ALIGNMENT.md#membership-check), three duplicate entries disappeared while all 18,971 distinct spot pixels were retained. Reprocess older observations in a fresh output directory before comparing regional totals. See [known limitations](docs/KNOWN_ISSUES.md).

**Area correction in dev5.** Use `area_msh` for the corrected area in millionths of a solar hemisphere. Check `area_method` before combining results from different releases. Existing tables keep their original numbers. See [surface area](docs/science/index.md#measure-the-surface-area) and [recalculating from saved masks](docs/STREAMING.md#correcting-earlier-measurements).

**Run the tests.** The [testing guide](TESTING.md) covers the test suite, including the 35.21° area comparison. See [individual results](test-results/README.md) for the offline and full-resolution runs.

## Five-minute offline example

From the unpacked directory, install the project into a fresh Python environment. Installation needs access to the dependencies. The example itself needs neither JSOC nor PyTorch.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install .
ssc example my-example
ssc inspect my-example
ssc verify my-example
```

On Windows PowerShell, use `.venv\Scripts\Activate.ps1` to activate the environment. To install the packaged wheel, run `python -m pip install dist/sheffield_solar_catalog-0.2.0.dev19-py3-none-any.whl`.

```python
import ssc

catalog = ssc.example("my-example")
print(catalog.summary())
print(catalog.coverage())
print(catalog.measure()[["feature", "obs_type", "n_pixels", "mean", "unit"]])
print([path for path in catalog.files if path.suffix == ".png"])
```

The [reference products](examples/reference/) include ready-to-open figures, FITS cutouts, a CSV, SQLite and the portable manifest. Generate your own copy with the example above to get the private index and raw fixture as well.

Expect one synthetic HARP, one whole spot of 697 pixels, one umbra of 109 pixels and 588 remaining pixels. The six rows include three masks measured on two images. The example generates FITS locally, uses a deterministic fixture prediction, and exercises registration, fixed umbra detection, measurement, the persistent index, figures and database export. Its manifest identifies the source as `synthetic`. It gives no estimate of U-Net accuracy.

## What can be claimed

The segmentation builds on [Chen et al. (2025)](https://doi.org/10.3847/1538-4357/adac5e) and [Wang et al. (2026)](https://doi.org/10.3847/1538-4357/ae22d6). SSC fits two clusters to unquantised foreground intensities. The [15% relative contrast criterion](docs/MODEL_CARD.md#umbra-separation) is specific to SSC. The published count correlation cannot establish pixel-level boundary accuracy for this adaptation. A spot that cannot be split retains its whole-spot measurements, receives `unsplit` and has no inferred penumbra-only row.

Position and surface area have numerical checks given a mask and WCS. The [publication guide](docs/PUBLICATION.md) separates these checks from segmentation accuracy and the experimental magnetic and derived diagnostics. The [verification record](VERIFICATION.md) gives the measured results.

## Reproduce an analysis

Try the two offline tutorials on [creating a catalogue](examples/01_catalogue.ipynb) and [checking the results](examples/02_validation.ipynb). The streamed workflow writes `METHODS.md`, `CITATION.bib` and `run_config.json` alongside the data. Treat the methods text as a draft for the recorded run. A replay uses the same SSC version and source identity and generates a new run ID.

```python
import ssc

catalog = ssc.open_catalog("my-example")
print(catalog.describe("area_msh"))
print(catalog.methods())
print(catalog.cite("bibtex"))
plan = ssc.load_config("my-example/run_config.json", out_dir="repeated")
print(plan.summary())
repeated = plan.run()
assert repeated.verify()["ok"]
```

```bash
ssc doctor
ssc describe unsigned_flux_mx
ssc cite --bibtex
ssc methods my-example
ssc plan 2023-07-01T11:59:23 --save-config planned.json --seconds-per-slot 30
```

`ssc doctor` checks inference dependencies, the requested device and checkpoint configuration locally. A configured URL does not guarantee that the asset has been published. The offline exercise still runs. Replace the illustrative 30 seconds with a measured rate. See [planning and replay](docs/REPRODUCIBILITY.md).

## Optional magnetic analysis

Use [potential fields and polarity inversion lines](docs/POTENTIAL.md) to generate separate photospheric and modelled magnetic tables. The default workflow keeps this calculation off. The [offline report](examples/reference/report.html) and [2 Mm map](examples/reference/field-2Mm.png) illustrate the synthetic example.

~~~python
import ssc

catalog = ssc.example(
    "model-example",
    formats=("csv", "sqlite", "html"),
    extrapolation=ssc.PotentialField(heights_mm=[0, 1, 2, 5, 10, 20]),
)
print(catalog.atmospheric_table("decay_index"))
~~~

## Choose what to save

The default table contains 13 fields. Select individual measurements or a preset with [output settings](docs/OUTPUTS.md). Open the [sample HTML report](examples/reference/report.html) to preview the results.

~~~python
import ssc

catalog = ssc.example(
    "small-example",
    formats=("csv", "sqlite", "html"),
    columns=["area_msh", "unsigned_flux_mx"],
)
print(catalog.spots())
print(catalog.regions())
catalog.export("more-fields", formats="csv", columns="all")
~~~

## Run with real observations

1. Install PyTorch for the machine. `python -m pip install ".[nn]"` installs the default compatible package. Pinned environments are described in [Reproducibility](docs/REPRODUCIBILITY.md).
2. Use `ssc.configure(email=...)` or set `JSOC_EMAIL` to a [registered address](http://jsoc.stanford.edu/ajax/register_email.html). For stored FITS use `local=True` and point `data_dir` at the folder containing `obs/` and `harp/`.
3. Set `SSC_UNET_CHECKPOINT` to the local state dictionary or `SSC_UNET_MODEL_URL` to its trusted HTTPS location. The manifest pins the supplied checkpoint by default.
4. Preview a short interval. Include the checkpoint, raw FITS and the whole result directory in any long-term retention plan.

```python
import ssc

request = ssc.plan(
    start="2023-07-01 11:59:23",  # UTC for the 12:00:00 TAI slot
    cadence=60,
    data_dir="hmi",
    out_dir="july",
    formats=("sqlite", "csv", "png", "fits", "html"),
    columns="basic",
    device="auto",
    quality="flag",
)
preview = request.summary()
print(preview)
if not preview["blockers"]:
    ssc.enable_logging()
    catalog = request.run()
    print(catalog.summary())
    print(catalog.failure_table())
    print(catalog.verify())
```

`ssc.run(...)` is the direct equivalent. Omit `end` for a single observation. A range includes the start and excludes the end. Times are UTC. Cadence is a positive whole number of minutes. Fractional seconds and non-integral minute durations are rejected to avoid silently rounding the query.

```bash
ssc plan 2023-07-01 2023-07-02 --cadence 60 --formats sqlite png --out-dir july-day
ssc run 2023-07-01 2023-07-02 --cadence 60 --formats sqlite png --out-dir july-day
ssc resume july-day
ssc inspect july-day
ssc verify july-day
```

The command line reports a nonzero status for blockers, gaps or integrity failures. `ssc verify july-day --products-only` allows inspection after archiving raw inputs elsewhere. `ssc.plan` performs local checks only. A missing dependency, unusable checkpoint or unavailable device stops new remote acquisition.

## Read a catalogue

```python
catalog = ssc.open_catalog("july")
print(catalog.summary())
print(catalog.failure_table())
for frame in catalog.iter_measurements(chunksize=5000):
    outer = frame.query("feature == 'whole_spot' and obs_type == 'continuum'")
    print(outer[["time", "noaa", "harpnum", "area_msh", "spherical_area_msh"]])

if catalog.noaa_numbers:
    region = catalog.select(noaa=catalog.noaa_numbers[0])
    region.export("one-region", formats=("csv", "sqlite", "png"))
```

`len(catalog)` counts region records. Count whole spots with the public SQLite query below. Totals span independent HARP detections. Overlapping patches may share physical pixels.

```sql
SELECT time, noaa, harpnum, COUNT(*) AS whole_spots
FROM features
WHERE feature = 'whole_spot'
GROUP BY time, noaa, harpnum;
```

**Check coverage before interpreting missing rows.** A quiet numbered region, an unnumbered HARP, a missing input and a failed calculation have different statuses. The primary `area_*` fields now use the full spherical Jacobian. The independent `spherical_area_*` fields still use pixel corners. Summed magnetic samples are in gauss. Experimental flux estimates integrate the estimated radial field over valid surface areas.

## Guides

- [Real HMI tutorials](docs/gallery/index.md#real-hmi-observation), [measurement methods](docs/science/index.md) and [BibTeX](CITATION.bib)
- [User controls and fixed scientific settings](docs/PARAMETERS.md)
- [Long runs, recovery, relocation and selection](docs/STREAMING.md)
- [Data dictionary](docs/DATA_DICTIONARY.md) and [manifest schema](ssc/run.schema.json)
- [Model card](docs/MODEL_CARD.md), [alignment](docs/ALIGNMENT.md) and [current limitations](docs/KNOWN_ISSUES.md)
- [Reproducibility](docs/REPRODUCIBILITY.md) and [release checklist](docs/RELEASE.md)
- [Changes](CHANGELOG.md), [citation metadata](CITATION.cff), [core licence](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md)

The API for exploratory work remains `ssc.download()` or `ssc.load()` followed by `ssc.contour()` and `Catalog.save()`. These eager operations hold selected observations in memory. Use the default streaming workflow for a sampling inventory, resumable results and a schema 2.4 run record.

