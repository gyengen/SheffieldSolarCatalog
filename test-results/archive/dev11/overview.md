# SSC 0.2.0.dev11 verification

All 136 cases executed with full-resolution HMI data passed. Three required other inputs or hardware. The [five suites](../../../tests/README.md) group 139 selectable cases by the question each addresses. A case is one set of test inputs. For example, four latitudes exercise the same surface-area calculation.

## Installed-wheel results

Both runs used Linux, Python 3.12.16 and CPU PyTorch. Neither run had failures or errors. Each row counts cases once per run.

| Verification objective | Cases | Bundled data passed | Skipped | With HMI passed | Skipped |
|---|---:|---:|---:|---:|---:|
| [Geometrical and spatial consistency](../../../tests/geometry/) | 50 | 46 | 4 | 49 | 1 |
| [Feature identification and segmentation](../../../tests/segmentation/) | 18 | 17 | 1 | 17 | 1 |
| [Scientific measurements and catalogue generation](../../../tests/measurements/) | 21 | 21 | 0 | 21 | 0 |
| [Magnetic field modelling](../../../tests/magnetic_modelling/) | 15 | 14 | 1 | 14 | 1 |
| [Reproducibility and operational reliability](../../../tests/reliability/) | 35 | 35 | 0 | 35 | 0 |
| **Total** | **139** | **133** | **6** | **136** | **3** |

## What the tests establish

The 1 January 2012 HMI observation enabled three additional checks. Registration had to agree within 0.5 pixel, and two area calculations had to agree within 0.01% at five disc positions. The other checks exercised potential-field modelling and umbral intensity screening on that observation. All three are counted under geometry because they use the same registered inputs.

Two CUDA checks required a GPU. Rebuilding the archived fixture required the exact 1 July 2023 observation. All three remained untested in these runs.

These results establish consistency for the tested inputs. The intensity check used proxy masks. Estimating detection completeness, segmentation bias or magnetic accuracy on the Sun requires independent observations and reference measurements.

## Explore the evidence

- [Browse individual outcomes and current test names](cases.md)
- [Read the full report and reproduction instructions](verification.md)
- [Inspect the machine-readable results](README.md)
- [Run a suite or an individual case](../../../TESTING.md)
- [Consult the dev8 and dev9 archive](../)
