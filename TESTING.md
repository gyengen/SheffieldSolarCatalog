# 2. Running the test suite

For a quick check right after installing SSC, see [2. Verify installation](docs/start/verify.md). This page covers all `ssc self-test` options for end users (Part 1) and the developer `pytest` suites, optional raw-HMI/CUDA tests, and CI setup (Part 2).

## Part 1: Verify an installed package (`ssc self-test`)

Run `ssc self-test` from your terminal (or call `ssc.self_test()` in Python) to execute the bundled verification suites in isolated processes:

```bash
ssc self-test                                      # full suite (includes JSOC acquisition)
ssc self-test --offline                            # skip JSOC acquisition and network checks
ssc self-test --data-dir /path/to/one_slot         # run offline + local 1 July 2023 HMI checks
ssc self-test --suite geometry --offline --verbose # run one suite with verbose output
ssc self-test --suite acquisition --refresh        # force a fresh live JSOC export check
```

Or from Python:

```python
import ssc

report = ssc.self_test(offline=True, out_dir="my_checks", open_report=True)
print(report.status, report.passed, report.failed, report.blocked, report.skipped)
print(report.summary("geometry"))
print(report.html_path)
```

### Command-line options

| Flag | What it does |
| --- | --- |
| `--suite <name>` | Run one suite (`environment`, `acquisition`, `geometry`, `segmentation`, `measurements`, `magnetic_modelling`, `reliability`) or `all` (default). |
| `--offline` / `--no-offline` | Skip live JSOC acquisition and cache checks (`--no-offline` overrides saved `offline=True` preferences). |
| `--data-dir <path>` | Point to a local single-slot HMI directory (`obs/` and `harp/`). Takes precedence over both online export and `--offline`. Can also be set via `SSC_TEST_DATA`. |
| `--refresh` | Ignore cached reference exports and request a fresh live JSOC export (cannot be combined with `--offline`, `--data-dir`, or a non-acquisition `--suite`). |
| `--out-dir <path>` | Directory for report outputs (default: `ssc_verification/` under your configured `working_dir`). Existing directories receive a fresh run subfolder. |
| `--open-report` | Open the generated `report.html` in your default browser after completion. |
| `--verbose` | Print per-case diagnostics while running. |

### Acquisition caching and timeouts

- **Live acquisition:** Needs a [registered JSOC email](docs/start/online.md#1-register-your-jsoc-email), network access, and temporary disk space for 19 FITS files (~130 MiB). A fresh export takes several minutes and has a 15-minute timeout; cached/local acquisition and all other suites have a 30-minute timeout per suite.
- **Reference cache:** Successful exports are cached under `working_dir/ssc_verification/reference/`. Later runs verify file digests and skip live downloads while the cache is valid. Remove that folder or pass `--refresh` to force a fresh export.
- **Standalone suites:** Running a single scientific suite (such as `--suite geometry`) never triggers a JSOC download. Use `--suite acquisition` to diagnose JSOC access alone.

### Output files and exit codes

Each run writes:

- **`report.html`** — interactive report with outcome filters, module drill-downs, acceptance criteria, and residual charts.
- **`report.json`** — structured machine-readable results and acceptance criteria.
- **`results.xml`** — JUnit XML with measured values stored as testcase properties.
- **`environment.json`** — software versions, hardware, and checkpoint digests (review before sharing publicly).
- **`verification.log`** — per-case outcomes and elapsed times.

| Outcome | Exit code | Interpretation |
| --- | ---: | --- |
| `Passed` | `0` | All requested cases passed. |
| `Passed with limitations` | `0` | Executed cases passed and optional checks (e.g. CUDA, PyTorch, PyArrow, or skipped acquisition) were skipped. |
| `Failed` | `1` | One or more checks failed. Dependent cases are marked `blocked` (for example, a missing JSOC email fails 1 check and blocks the remaining 6 acquisition cases) while independent suites continue. |
| `Incomplete` | `2` | Execution was interrupted, collection failed, or every requested case was skipped (for example, `--suite acquisition --offline`). |

The installed wheel runs the bundled tests in fresh Python processes with isolated preferences and automatic third-party pytest plugin loading disabled. When PyTorch and local weights are available, the `environment` suite verifies the SHA-256 digest and runs a 64 × 64 ramp forward pass. See [1. Verification results](VERIFICATION.md) for recorded runs.

---

## Part 2: Developer `pytest` suite and optional checks

From the repository root, `pytest` is installed with SSC's core dependencies; the `[dev]` extra adds `ruff` for linting (install `[nn]` for PyTorch checks and `[parquet]` for Parquet round-trip checks):

```bash
python -m pip install -e ".[dev]"
python -m pytest -q -ra
```

`pytest` runs offline by default and skips tests whose optional dependencies or external HMI files are absent. Targeted examples:

```bash
# Run one objective folder
python -m pytest tests/geometry -ra

# Run only the surface-area comparison checks
python -m pytest tests/geometry/test_surface_area.py tests/geometry/test_hmi_reference_geometry.py -v

# Run a single parameterised latitude case
python -m pytest tests/geometry/test_hmi_reference_geometry.py -k B35 -v

# Save a fresh JUnit report (keep bundled reports under test-results/ unchanged)
python -m pytest -ra --junitxml=local-results.xml
```

### Offline notebooks

To validate and execute the example notebook in [examples/](examples/) inside an isolated temporary directory (requires `ipython` and `nbformat`):

```bash
python examples/check_notebooks.py
```

### Find a specific check

The [seven verification objectives](tests/README.md) span 14 modules:

| Objective (`--suite`) | Module | What it tests |
| --- | --- | --- |
| `environment` | [test_environment.py](tests/environment/test_environment.py) | CPU, directories, PyTorch, selected device, CUDA parity, and model digest |
| `acquisition` | [test_data_acquisition.py](tests/acquisition/test_data_acquisition.py) | Email, connectivity, registration, discovery, FITS export, and integrity |
| `geometry` | [test_surface_area.py](tests/geometry/test_surface_area.py) | Exact surface integrals, latitude, rotated/mirrored grids, shear, longitude wrap, invalid coordinates, narrow crops, units, and legacy method labels |
| `geometry` | [test_hmi_reference_geometry.py](tests/geometry/test_hmi_reference_geometry.py) | Five HMI rectangles, all ten numbered HARP footprints, recorded geometry, overlapping masks, and Cartesian cross-check |
| `geometry` | [test_image_registration_and_harp_membership.py](tests/geometry/test_image_registration_and_harp_membership.py) | WCS offsets, inclusive bounds, orientation, HARP origins, pipeline handling, optional full-resolution FITS, field conversion, and active/quiet samples |
| `segmentation` | [test_umbra_separation.py](tests/segmentation/test_umbra_separation.py) | Relative contrast, K-means optimum, component assignment, synthetic truth, unsplit masks, and heliographic coordinates |
| `segmentation` | [test_mask_refinement_and_inference.py](tests/segmentation/test_mask_refinement_and_inference.py) | Spherical triangles, area additivity, fixed umbra refinement, convergence, controlled neural probability diagnostics, soft umbral-floor normalisation, mock checkpoint download, tile blending, forward pass, and optional CUDA parity |
| `measurements` | [test_measurements_and_exports.py](tests/measurements/test_measurements_and_exports.py) | Flux, absolute-flux-weighted magnetic centroids and offsets, population statistical moments (skewness and excess kurtosis), projected shape, quality flags, summaries, overlap, column selection, HTML, and optional Parquet |
| `measurements` | [test_feature_catalogue.py](tests/measurements/test_feature_catalogue.py) | Contours, holes, noise, parent associations, empty results, SQLite updates, timestamps, public API, and fixed settings |
| `magnetic_modelling` | [test_potential_field.py](tests/magnetic_modelling/test_potential_field.py) | Harmonic fields, boundary conditions, divergence/curl, PILs, active-region flux, critical heights, isolated vector diagnostics, analytical Fourier and buried-bipole height profiles, archive reuse, and visualisation (see [4. Magnetic structure and potential fields](docs/POTENTIAL.md)) |
| `reliability` | [test_user_verification.py](tests/reliability/test_user_verification.py) | Private settings, precedence, failure isolation, and report consistency |
| `reliability` | [test_provenance_and_replay.py](tests/reliability/test_provenance_and_replay.py) | Citation, methods, dictionary, replay, diagnostics, time estimates, progress, and experimental status |
| `reliability` | [test_streaming_and_recovery.py](tests/reliability/test_streaming_and_recovery.py) | Request validation, coverage, quality flags, missing samples, incomplete downloads, restarts, failed writes, corruption, relinking, selection, exports, and manifests |
| `reliability` | [test_model_integrity_and_coverage.py](tests/reliability/test_model_integrity_and_coverage.py) | U-Net SHA-256 pinning, `download_model()` API/CLI caching, and model registry download target |

### Offline area benchmark fixtures

The [numerical WCS fixture](tests/data/hmi-20230701.json) and [compressed region masks](tests/data/hmi-20230701.npz) are derived from the 1 July 2023 12:00:00 TAI HMI slot (no intensities, magnetograms, or trained predictions). Offline tests reconstruct maps from the saved WCS and verify geometry against [recorded full-resolution areas](tests/data/hmi-20230701-areas.json):

| Check | Regression threshold |
| --- | ---: |
| Analytic 1° × 1° rectangle (all three units) | Relative error ≤ $10^{-7}$ |
| Five HMI rectangles (Jacobian and Cartesian totals vs. spherical corners) | Absolute relative difference < $10^{-4}$ |
| Each numbered HARP (Jacobian total vs. spherical corners) | Absolute relative difference < $2 \times 10^{-4}$ |
| Individual pixels within HARP test masks | Absolute relative difference < $3 \times 10^{-4}$ |

<details>
<summary>Historical benchmark details (35.21° patch &amp; pre-membership masks)</summary>

At latitude 35.21° and longitude −0.41° relative to central meridian, the retired gradient-product estimator gave 66.9326 MSH versus 54.68385 MSH from both the spherical Jacobian and spherical-corner estimators (a 22.40% bias on that rectangle). The frozen area benchmark retains historical `bitmap > 1` masks so original pixel counts remain reproducible; full-resolution tests check the current [HARP membership rule](docs/ALIGNMENT.md#membership-check) (codes 33 and 34, 441,163 aligned pixels, zero shared member pixels) separately.

</details>

These are numerical regression tolerances on the test fixtures, not estimates of observational uncertainty or trained-model accuracy.

### Optional raw-image and hardware checks

Set `SSC_TEST_DATA` to a directory containing the 19 reference FITS files listed in [the input inventory](tests/data/hmi-20230701.json) (keeping the original filenames and `obs/` + `harp/` layout):

```bash
export SSC_TEST_DATA="/path/to/ssc_data/data"
python -m pytest -m external_hmi -v
```

On Windows PowerShell use `$env:SSC_TEST_DATA = "C:\path\to\ssc_data\data"`. To run PyTorch or CUDA tests directly:

```bash
python -m pytest -m torch -v
python -m pytest -m cuda -v
```

To rebuild candidate numerical geometry fixtures for review without overwriting stored files, run `python tests/build_hmi_fixture.py "$SSC_TEST_DATA" rebuilt-geometry`. To reproduce the isolated installed-wheel verification runs outside a source checkout, clear `SSC_TEST_DATA`/`SSC_UNET_CHECKPOINT`/`SSC_UNET_MODEL_SHA256`, point `SSC_MODEL_CACHE_DIR` at a fresh temp directory, and run `ssc self-test --offline` and `ssc self-test --data-dir "$HMI_ROOT"` (see [6. Reproduce and share](docs/REPRODUCIBILITY.md)).

### Continuous integration

The [CI workflow](.github/workflows/test.yml) builds the wheel, tests it outside the source checkout, runs the offline self-test and example notebook, and archives JUnit and self-test reports. The full matrix runs on Linux; Windows and macOS smoke jobs run the `environment` and `geometry` suites on Python 3.12.
