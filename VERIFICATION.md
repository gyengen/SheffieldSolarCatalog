# SSC 0.2.0.dev12 verification

Run `ssc self-test` to check your installation. It attempts a real JSOC export first. Use `ssc self-test --offline` to run without network access or `ssc self-test --data-dir PATH` to supply one HMI observation. Open the reported HTML file for results and suggested actions.

## Table 2. Verification by objective

Each column pair represents a separate installed-wheel run. Both used Python 3.12.16 on Linux with CPU PyTorch and PyArrow. Neither had failures, blocked cases or execution errors. The [separate live acquisition check](test-results/verification.md) found a mismatch with the archived FITS files.

| Verification objective | Cases | Offline passed | Skipped | Local HMI passed | Skipped |
|---|---:|---:|---:|---:|---:|
| [Data acquisition and connectivity](tests/acquisition/) | 6 | 0 | 6 | 1 | 5 |
| [Geometrical and spatial consistency](tests/geometry/) | 50 | 46 | 4 | 49 | 1 |
| [Feature identification and segmentation](tests/segmentation/) | 18 | 17 | 1 | 17 | 1 |
| [Scientific measurements and catalogue generation](tests/measurements/) | 21 | 21 | 0 | 21 | 0 |
| [Magnetic field modelling](tests/magnetic_modelling/) | 15 | 14 | 1 | 14 | 1 |
| [Reproducibility and operational reliability](tests/reliability/) | 45 | 45 | 0 | 45 | 0 |
| **Total** | **155** | **143** | **12** | **147** | **8** |

## Interpretation

The six suites retain the 139 dev11 cases and add six acquisition checks and ten checks of preferences and reporting. Separate parameter combinations count as individual cases. A translation, rotation and change of pixel scale, for example, can each cause misregistration.

Supplying the 1 January 2012 observation enabled local FITS integrity, alignment and area comparisons, potential-field modelling and intensity screening. The last three integration cases share a registered observation and are counted under geometry. Registration had to agree within 0.5 pixel. At five disc positions the relative area differences had to be below 0.0001.

Five online steps were skipped in local mode, two cases required CUDA and exact replay required the original 1 July 2023 files. Intensity screening used proxy spot masks. Measuring the accuracy of released model weights or observational completeness requires independent validation.

[All cases](test-results/cases.md) · [Machine-readable evidence](test-results/README.md) · [Acquisition and reproduction notes](test-results/verification.md) · [Earlier verification reports](test-results/archive/)
