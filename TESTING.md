# 2. Running the test suite

For a quick check right after installing SSC, see [2. Verify installation](docs/start/verify.md). This page covers all `ssc self-test` modes, developer `pytest` suites, and optional raw-HMI or CUDA checks.

## Verify an installed package

```bash
ssc self-test
ssc self-test --offline
ssc self-test --data-dir /path/to/one_slot
ssc self-test --suite geometry --offline --verbose
ssc self-test --suite geometry --data-dir /path/to/one_slot
ssc self-test --suite environment
```

These are alternative commands. The first runs all available cases across the [verification suites](tests/README.md). Acquisition follows the environment checks and can request 19 FITS files from JSOC. It needs a [registered email](docs/CONFIGURATION.md), temporary disk space and network access. A fresh export can take several minutes. SSC saves successful reference exports under `working_dir/ssc_verification/reference`. Later runs verify the digests and skip live checks when the cache is valid. Use `ssc self-test --refresh` or `ssc.self_test(refresh=True)` to repeat the live checks. Older generations stay on disk. Remove the reference directory between runs to clear the cache. Acquisition has a fifteen-minute time limit. Other suites each have a thirty-minute limit.

Offline mode skips the seven acquisition checks and cache and runs all available independent checks. Local mode uses one continuum image, magnetogram and associated HARP bitmaps under the supplied directory, skips the five online stages and checks input integrity plus pixel and header agreement for the July reference. `SSC_TEST_DATA` also selects local mode. A supplied directory takes precedence over online export. A single scientific suite never requests a download. Use `--suite acquisition` to diagnose JSOC alone.

```python
import ssc

report = ssc.self_test(offline=True, out_dir="my_checks", open_report=True)
print(report.status, report.passed, report.failed, report.blocked, report.skipped)
print(report.summary("geometry"))
print(report.html_path)
```

Reports go into `ssc_verification` under the working directory unless `out_dir` is supplied. Existing directories receive a fresh run subdirectory. Open `report.html` locally to filter by outcome, expand modules and inspect measurements. Each case lists its acceptance criteria in HTML and JSON. JUnit records measured values as testcase properties. The area chart expresses each absolute residual as a percentage of its allowed limit. Interrupted workers retain completed results and count remaining cases as incomplete. `report.json` holds structured results, `results.xml` is JUnit, `environment.json` records software, hardware and digests, and `verification.log` records case outcomes and times. Review environment details before publishing.

| Outcome | Interpretation |
|---|---|
| Passed | All requested cases passed |
| Passed with limitations | Executed cases passed and optional checks were skipped |
| Failed | A check failed. Dependent cases are blocked and independent checks continue |
| Incomplete | Collection or execution failed, the user interrupted execution or no checks ran |

The CLI returns 0 for either passing outcome, 1 for failed checks and 2 for incomplete execution. Python returns a report with `exit_code`. A missing email causes one failure. Register the address, configure it and retry. A connectivity failure calls for checking JSOC availability. See [FITS comparison](tests/acquisition/) for the distinction between scientific inputs and exact file identity. Missing CUDA, PyArrow or PyTorch causes skips where applicable.

The installed wheel includes a copy of the canonical test modules and reference inputs. Verification runs these in fresh Python processes with isolated preferences and automatic pytest plugin loading disabled. The environment suite tests an available local checkpoint with a 64 × 64 intensity ramp. This verifies loading and finite output. Observational completeness requires independent measurements. [Recorded runs](VERIFICATION.md) describe their own environments.

## Developer checks

From the unpacked project directory, install the project and its development dependencies once in a Python environment.

```bash
python -m pip install ".[dev]"
python -m pytest -q -ra
```

The second command works offline. It reports each unavailable optional test as skipped. The default development installation needs no trained weights, JSOC account, raw HMI files or GPU. To run only the area checks, use

```bash
python -m pytest tests/geometry/test_surface_area.py tests/geometry/test_hmi_reference_geometry.py -v
```

To run just the original 35.21° comparison, use

```bash
python -m pytest tests/geometry/test_hmi_reference_geometry.py -k B35 -v
```

For a fresh machine-readable report, append `--junitxml=local-results.xml` to the pytest command. Keep the bundled reports as a record of the verified run. For the locked setup see [Reproducibility](docs/REPRODUCIBILITY.md).

Install the optional Parquet extra to test Parquet round trips. The [recorded results](VERIFICATION.md) distinguish optional dependencies from failures.

The [potential-field tests](tests/magnetic_modelling/test_potential_field.py) cover analytic solutions, boundary recovery, divergence and curl, PILs, critical heights, archive reuse and visualisation. The full HMI run adds a real magnetogram check for a central patch. See the [field guide](docs/POTENTIAL.md) for limitations.

## Offline tutorials

The two [notebooks](examples/) are ordinary Python notebooks. Open them with a Jupyter kernel containing SSC and run all cells. For automated checks, install `ipython` and `nbformat` alongside SSC and run `python examples/check_notebooks.py`. This validates the notebook format and executes every code cell sequentially in IPython, using a fresh temporary working directory for each notebook.

## Find a specific check

The [seven verification objectives](tests/README.md) group tests by the question they answer. Run a whole suite with, for example, `python -m pytest tests/geometry -ra`.

| Objective | Module | What it tests |
|---|---|---|
| Installation and computational environment | [Environment](tests/environment/test_environment.py) | CPU, directories, PyTorch, selected device, CUDA parity and model digest |
| Data acquisition and connectivity | [Acquisition](tests/acquisition/test_data_acquisition.py) | Email, connectivity, registration, discovery, FITS export and integrity |
| Reproducibility and operational reliability | [Preferences and reporting](tests/reliability/test_user_verification.py) | Private settings, precedence, failure isolation and report consistency |
| Geometrical and spatial consistency | [test_surface_area.py](tests/geometry/test_surface_area.py) | Exact surface integrals, latitude, rotated and mirrored grids, shear, longitude wrap, invalid coordinates, narrow crops, strip edges, units, method identifiers and reading older results |
| Geometrical and spatial consistency | [test_hmi_reference_geometry.py](tests/geometry/test_hmi_reference_geometry.py) | The five HMI rectangles, all ten numbered HARP footprints, the recorded geometry, overlapping masks and a third Cartesian calculation |
| Geometrical and spatial consistency | [test_image_registration_and_harp_membership.py](tests/geometry/test_image_registration_and_harp_membership.py) | WCS offsets, inclusive bounds, orientation, HARP origins, pipeline behaviour, optional full-resolution FITS, field conversion and independent active and quiet pixel samples |
| Feature identification and segmentation | [test_umbra_separation.py](tests/segmentation/test_umbra_separation.py) | Relative contrast, K-means optimum, component assignment, synthetic truth, unsplit masks and heliographic coordinates |
| Feature identification and segmentation | [test_mask_refinement_and_inference.py](tests/segmentation/test_mask_refinement_and_inference.py) | Spherical triangles, area additivity, fixed umbra refinement, convergence, checkpoint transfer with a mock, tile blending, network forward pass and optional CUDA comparison |
| Scientific measurements and catalogue generation | [test_measurements_and_exports.py](tests/measurements/test_measurements_and_exports.py) | Flux, projected shape, quality, summaries, overlap, column selection, HTML and optional Parquet |
| Scientific measurements and catalogue generation | [test_feature_catalogue.py](tests/measurements/test_feature_catalogue.py) | Contours, holes, noise, parent associations, empty results, SQLite updates, timestamps, public API and fixed settings |
| Magnetic field modelling | [test_potential_field.py](tests/magnetic_modelling/test_potential_field.py) | Harmonic fields, boundary conditions, inversion lines and persistence |
| Reproducibility and operational reliability | [test_provenance_and_replay.py](tests/reliability/test_provenance_and_replay.py) | Citation, methods, dictionary, replay, diagnostics, time estimates, progress and experimental status |
| Reproducibility and operational reliability | [test_streaming_and_recovery.py](tests/reliability/test_streaming_and_recovery.py) | Request validation, coverage, quality flags, missing samples, incomplete downloads, restarts, failed writes, file corruption, relinking, selection, exports and manifests |
| Reproducibility and operational reliability | [test_model_integrity_and_coverage.py](tests/reliability/test_model_integrity_and_coverage.py) | Model digest, registry, HARP coverage and preserved diagnostic reports |

## Reproduce the area comparison without the raw observations

The [numerical WCS information](tests/data/hmi-20230701.json) and [compressed region masks](tests/data/hmi-20230701.npz) are derived from the HMI slot at 2023-07-01 12:00:00 TAI. They contain no continuum intensities, magnetic values, trained predictions or hand-labelled sunspots. The offline tests construct maps using the saved WCS, recompute the geometry, and check results against the [earlier full-resolution measurements](tests/data/hmi-20230701-areas.json). Both estimators use the same image coordinates.

For the five 32 × 32 pixel rectangles, the tests compare the earlier gradient product, the full spherical Jacobian, spherical triangles at the pixel corners and a cross product of three-dimensional tangent vectors. At latitude 35.21° and longitude −0.41° relative to the central meridian, the earlier calculation gives 66.9326 millionths of a solar hemisphere. The Jacobian gives 54.68385 and the corner calculation gives 54.68385 at this precision. The difference of 22.40% applies to this rectangle.

The frozen area benchmark retains the pre-dev10 selection (`bitmap > 1`) so the original pixel counts, shared pixels and area comparisons remain reproducible. The full-resolution test checks the historical masks separately from the [current membership rule](docs/ALIGNMENT.md#membership-check). It verifies that code 2 is excluded, all 441,163 aligned member pixels are retained before continuum filtering and no two numbered patches share a member pixel on this observation.

| Check | Regression threshold |
|---|---:|
| Analytic 1° × 1° rectangle, all three units | Relative error ≤ 10⁻⁷ |
| Five HMI rectangles, Jacobian and Cartesian totals versus corners | Absolute relative difference < 10⁻⁴ |
| Each numbered HARP, Jacobian total versus corners | Absolute relative difference < 2 × 10⁻⁴ |
| Individual pixels within the HARP test masks | Absolute relative difference < 3 × 10⁻⁴ |

These are numerical regression limits on these fixtures. They are not estimates of observational uncertainty or trained-model accuracy.

## Optional raw-image and hardware checks

Set `SSC_TEST_DATA` to a directory containing a single continuum, magnetogram and corresponding HARP bitmaps. For exact reproduction, use the 19 FITS files listed by filename and SHA-256 in [the input inventory](tests/data/hmi-20230701.json). The reference files came from `ssc_data/data` in the [U-Net reference project](https://github.com/cjing00923/Automated-Sunspot-Segmentation). Keep the original time-stamped filenames and directory structure.

```bash
export SSC_TEST_DATA="/path/to/ssc_data/data"
python -m pytest -m external_hmi -v
```

On PowerShell use `$env:SSC_TEST_DATA = "C:\path\to\ssc_data\data"` before pytest. The full-resolution tests use the original data for alignment, the five area checks, verification of the saved masks, and a comparison of global and regional radial fields. The full suite, standalone geometry and direct pytest compare the same pixel and metadata digests for the July reference. A changed scientific input fails. If only file identity differs, exact replay is skipped. The exact reference check requires the listed files. A different observation cannot be substituted for it.

To rebuild the numerical geometry inputs for review, choose a new empty destination and run `python tests/build_hmi_fixture.py "$SSC_TEST_DATA" rebuilt-geometry`. This writes separate candidate files. Running tests never replaces the stored reference values.

With a compatible PyTorch installation, run `python -m pytest -m torch -v`. A CUDA device enables the two `-m cuda` cases. The forward-pass test uses a reproducibly initialised model and the blending checks use a deterministic tile function. The environment suite additionally probes CUDA parity when available. Direct pytest never exports observations. Like the public runner, the environment module loads local weights after SHA-256 verification when PyTorch is installed.

To reproduce the recorded installed-wheel runs, use CPU PyTorch and PyArrow, work outside the checkout, unset `SSC_TEST_DATA` and use an empty model cache. Set `WEIGHTS` to the absolute path of the recorded U-Net checkpoint and `HMI_ROOT` to the original FITS directory.

```bash
unset SSC_TEST_DATA SSC_UNET_CHECKPOINT SSC_UNET_MODEL_SHA256
export SSC_MODEL_CACHE_DIR="$(mktemp -d)"
ssc self-test --offline --out-dir offline
export SSC_UNET_CHECKPOINT="$WEIGHTS"
ssc self-test --data-dir "$HMI_ROOT" --out-dir local-hmi
```

For exact historical reproduction, use the recorded software version and [original acquisition notes](https://github.com/gyengen/SheffieldSolarCatalog/blob/01b4c732b8b857da61ffe167bc7362d22e0b1ad1/test-results/verification.md).

## Continuous integration

The [CI workflow](.github/workflows/test.yml) builds the package, tests the installed wheel outside the source checkout, runs the offline self-test and examples, and retains the JUnit and self-test reports per Python version.


Windows and macOS smoke jobs run the installed environment and geometry suites with Python 3.12. The complete CI matrix runs on Linux.
