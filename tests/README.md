# SSC verification objectives

Run all five suites with `python -m pytest tests -ra` from the project root. Select a directory to investigate one objective. The [testing guide](../TESTING.md) explains dependencies and numerical tolerances.

| Objective | Question | Cases |
|---|---| ---: |
| [Geometrical and spatial consistency](geometry/) | Do the continuum, magnetogram and HARP masks refer to the same pixels, and do those pixels have the correct surface area? | 50 |
| [Feature identification and segmentation](segmentation/) | Does SSC construct the intended masks and preserve unresolved spots? | 18 |
| [Scientific measurements and catalogue generation](measurements/) | Can a user trace a measurement back to the correct feature and recover it after export? | 21 |
| [Magnetic field modelling](magnetic_modelling/) | Does the optional potential-field solver reproduce known mathematical solutions? | 15 |
| [Reproducibility and operational reliability](reliability/) | Can a run be verified, resumed and replayed without silently changing its inputs or results? | 35 |
| **Total** | **Five verification objectives** | **139** |

One registration check has three cases because a translation, a rotation and a change of pixel scale can each misalign the images. These cases isolate different causes of failure. The [case index](../test-results/cases.md) links recorded outcomes to current pytest names.

## Reference inputs and acceptance

Each category links to the modules that define its numerical tolerances or exact checks. The [testing guide](../TESTING.md) describes the optional dependencies, HMI input hashes and controlled reference calculations. Run a specific parameter combination by quoting its complete node ID, for example

```bash
python -m pytest 'tests/geometry/test_image_registration_and_harp_membership.py::test_misregistration[rotation_0.2rad]' -v
python -m pytest 'tests/geometry/test_hmi_reference_geometry.py::test_published_area_comparison[B35.21_L-0.41]' -v
```

For installed-wheel testing, copy `tests/`, `benchmarks/`, `examples/` and `pyproject.toml` into an empty directory outside the checkout. Run pytest there using the environment containing the installed wheel. This keeps local package sources off the import path.

## Reading the results

Each module belongs to one primary objective. Some integration cases exercise more than one component. The geometry suite, for example, also checks the use of aligned HMI pixels in downstream measurements.

Pytest counts each input combination separately. Testing a surface integral at four latitudes produces four cases for one numerical claim. Use `python -m pytest --collect-only -q` to see the cases and `python -m pytest -ra --junitxml=local-results.xml` to record outcomes. Report skips separately and identify the tested revision. Historical reports retain their original file names.

Shared [reference data](data/) and the [fixture builder](build_hmi_fixture.py) serve several checks. Keep new tests in the suite whose question they address. Describe the reference and the failure condition in the test. Mark optional data and hardware requirements explicitly.

The [five-suite verification report](../test-results/verification.md) records the installed-wheel runs by objective. The results describe implementation behaviour under the stated conditions. Separate observational data are needed to measure scientific accuracy.
