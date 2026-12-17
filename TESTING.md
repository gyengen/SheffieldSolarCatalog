# Testing the Sheffield Solar Catalog

> The dev8 evidence below predates checkpoint receipt. For dev9 see the [model guide](docs/MODEL_RELEASE.md) and the new release notes. The baseline remains available for comparison.

The [test suite](tests/) includes the scientific comparisons reported for SSC 0.2.0.dev8. [Individual results](test-results/README.md) and the [validation report](docs/VALIDATION.md) give the outcomes and their interpretation. Tests and data travel with the ZIP and source distribution. Use either of those to run tests against an installed wheel.

See the [current five-suite verification results](test-results/verification.md) for the 139-case installed-wheel assessment. The earlier records below retain their original scope and module names.

## Run the tests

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

Install the optional Parquet extra to test Parquet round trips. The [current results](test-results/README.md) distinguish optional dependencies from failures.

The [potential-field tests](tests/magnetic_modelling/test_potential_field.py) cover analytic solutions, boundary recovery, divergence and curl, PILs, critical heights, archive reuse and visualisation. The full HMI run adds a real magnetogram check for a central patch. See the [field guide](docs/POTENTIAL.md) for limitations.

## Offline tutorials

The two [notebooks](examples/) are ordinary Python notebooks. Open them with a Jupyter kernel containing SSC and run all cells. For automated checks, install `ipython` and `nbformat` alongside SSC and run `python examples/check_notebooks.py`. This validates the notebook format and executes every code cell sequentially in IPython, using a fresh temporary working directory for each notebook.

## Find a specific check

The [five verification objectives](tests/README.md) group tests by the question they answer. Run a whole suite with, for example, `python -m pytest tests/geometry -ra`.

| Objective | Module | What it tests |
|---|---|---|
| Geometrical and spatial consistency | [test_surface_area.py](tests/geometry/test_surface_area.py) | Exact surface integrals, latitude, rotated and mirrored grids, shear, longitude wrap, invalid coordinates, narrow crops, strip edges, units, method identifiers and reading older results |
| Geometrical and spatial consistency | [test_hmi_reference_geometry.py](tests/geometry/test_hmi_reference_geometry.py) | The five HMI rectangles, all ten numbered HARP footprints, the recorded geometry, overlapping masks and a third Cartesian calculation |
| Geometrical and spatial consistency | [test_image_registration_and_harp_membership.py](tests/geometry/test_image_registration_and_harp_membership.py) | WCS offsets, inclusive bounds, orientation, HARP origins, pipeline behaviour, optional full-resolution FITS, field conversion and independent active and quiet pixel samples |
| Feature identification and segmentation | [test_umbra_separation.py](tests/segmentation/test_umbra_separation.py) | Peak thresholds, K-means optimum, component assignment, synthetic truth, unsplit masks and heliographic coordinates |
| Feature identification and segmentation | [test_mask_refinement_and_inference.py](tests/segmentation/test_mask_refinement_and_inference.py) | Spherical triangles, area additivity, fixed umbra refinement, convergence, checkpoint transfer with a mock, tile blending, network forward pass and optional CUDA comparison |
| Scientific measurements and catalogue generation | [test_measurements_and_exports.py](tests/measurements/test_measurements_and_exports.py) | Flux, projected shape, quality, summaries, overlap, column selection, HTML and optional Parquet |
| Scientific measurements and catalogue generation | [test_feature_catalogue.py](tests/measurements/test_feature_catalogue.py) | Contours, holes, noise, parent associations, empty results, SQLite updates, timestamps, public API and fixed settings |
| Magnetic field modelling | [test_potential_field.py](tests/magnetic_modelling/test_potential_field.py) | Harmonic fields, boundary conditions, inversion lines and persistence |
| Reproducibility and operational reliability | [test_provenance_and_replay.py](tests/reliability/test_provenance_and_replay.py) | Citation, methods, dictionary, replay, diagnostics, time estimates, progress and experimental status |
| Reproducibility and operational reliability | [test_streaming_and_recovery.py](tests/reliability/test_streaming_and_recovery.py) | Request validation, coverage, quality flags, missing samples, incomplete downloads, restarts, failed writes, file corruption, relinking, selection, exports and manifests |
| Reproducibility and operational reliability | [test_model_integrity_and_coverage.py](tests/reliability/test_model_integrity_and_coverage.py) | Model digest, registry, HARP coverage and preserved diagnostic reports |

## Reproduce the area comparison without the raw observations

The [numerical WCS information](tests/data/hmi-20230701.json) and [compressed region masks](tests/data/hmi-20230701.npz) are derived from the HMI slot at 2023-07-01 12:00:00 TAI. They contain no continuum intensities, magnetic values, trained predictions or hand-labelled sunspots. The offline tests construct maps using the saved WCS, recompute the geometry, and check results against the [earlier full-resolution measurements](benchmarks/hmi-20230701.json). Both estimators use the same image coordinates.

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
python benchmarks/hmi_geometry.py "$SSC_TEST_DATA" > local-hmi-report.json
```

On PowerShell use `$env:SSC_TEST_DATA = "C:\path\to\ssc_data\data"` before pytest. The full-resolution tests use the original data for alignment, the five area checks, verification of the saved masks, and a comparison of global and regional radial fields. The exact reference check requires the listed files. A different observation cannot be substituted for it.

To rebuild the numerical geometry inputs for review, choose a new empty destination and run `python tests/build_hmi_fixture.py "$SSC_TEST_DATA" rebuilt-geometry`. This writes separate candidate files. Running tests never replaces the stored reference values.

With a compatible PyTorch installation, run `python -m pytest -m torch -v`. A CUDA device enables the two `-m cuda` cases. The forward-pass test uses a reproducibly initialised model and the blending checks use a deterministic tile function. No test loads a trained solar checkpoint or requests a real JSOC export.

## Performance and continuous integration

The [benchmark directory](benchmarks/) also contains historical timing and memory reports for synthetic series of 1, 24 and 100 observations, plus a plotting run. Use the [performance instructions](docs/REPRODUCIBILITY.md#performance) to time your own machine. Runtime varies across machines and has no fixed pass threshold.

The [CI workflow](.github/workflows/test.yml) builds the package, tests the installed wheel outside the source checkout, runs the example and retains a JUnit report per Python version.

