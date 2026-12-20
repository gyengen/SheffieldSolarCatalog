# SSC verification objectives

Run `ssc self-test` from an installed wheel or use `ssc self-test --offline` without JSOC. Direct `python -m pytest tests -ra` skips live acquisition. The [testing guide](../TESTING.md) describes the dependencies and tolerances.

| Objective | Question | Cases |
|---|---| ---: |
| [Installation and computational environment](environment/) | Can the configured device and directories be used, and are optional resources available? | 6 |
| [Data acquisition and connectivity](acquisition/) | Can SSC obtain and read the reference observation from JSOC? | 7 |
| [Geometrical and spatial consistency](geometry/) | Do the continuum, magnetogram and HARP masks refer to the same pixels, and do those pixels have the correct surface area? | 49 |
| [Feature identification and segmentation](segmentation/) | Does SSC construct the intended masks and preserve unresolved spots? | 18 |
| [Scientific measurements and catalogue generation](measurements/) | Can a user trace a measurement back to the correct feature and recover it after export? | 21 |
| [Magnetic field modelling](magnetic_modelling/) | Does the optional potential-field solver reproduce known mathematical solutions? | 15 |
| [Reproducibility and operational reliability](reliability/) | Can a run be verified, resumed and replayed without silently changing its inputs or results? | 46 |
| **Total** | **Seven objectives across 14 modules** | **162** |

One registration check has three cases because a translation, a rotation and a change of pixel scale can each misalign the images. These cases isolate different causes of failure. The [case index](https://github.com/gyengen/SheffieldSolarCatalog/blob/01b4c732b8b857da61ffe167bc7362d22e0b1ad1/test-results/cases.md) lists the results for each case.

## Reference inputs and acceptance

Each category links to the modules that define its numerical tolerances or exact checks. The [testing guide](../TESTING.md) describes the optional dependencies, HMI input hashes and controlled reference calculations. Run a specific parameter combination by quoting its complete node ID, for example

```bash
python -m pytest 'tests/geometry/test_image_registration_and_harp_membership.py::test_misregistration[rotation_0.2rad]' -v
python -m pytest 'tests/geometry/test_hmi_reference_geometry.py::test_published_area_comparison[B35.21_L-0.41]' -v
```

For a direct developer comparison against the installed wheel, copy `tests/`, `examples/` and `pyproject.toml` into an empty directory outside the checkout. Run pytest there using the environment containing the installed wheel. This keeps local package sources off the import path.

## Reading the results

The [verification metadata](../ssc/verification/metadata.json) defines the plain-language titles and acceptance criteria. Update both alongside any change to an assertion. Each module belongs to one primary objective. Some integration cases exercise more than one component. The geometry suite, for example, also checks the use of aligned HMI pixels in downstream measurements.

Pytest counts each input combination separately. Testing a surface integral at four latitudes produces four cases for one numerical claim. Use `python -m pytest --collect-only -q` to see the cases and `python -m pytest -ra --junitxml=local-results.xml` to record outcomes. Report skips separately and identify the tested revision. Historical reports retain their original file names.

Shared [reference data](data/) and the [fixture builder](build_hmi_fixture.py) serve several checks. Extend an existing module when the objective is shared. Add a module only for a distinct objective. Use named parameters when the same check needs multiple inputs. Describe the reference and the failure condition in the test. Mark optional data and hardware requirements explicitly.

The [verification report](../VERIFICATION.md) records installed-wheel results by objective. Independent observations are needed to measure scientific accuracy.
