# SSC 0.2.0.dev14 verification

Run `ssc self-test` to check your installation. Use `--offline` to skip acquisition or `--refresh` to request a new JSOC export. Open the reported HTML file to review capabilities and expand individual modules.

## Table 2. Verification by objective

Each column pair represents a separate installed-wheel run. Both used Python 3.12.16 on Linux with CPU PyTorch and PyArrow. Neither had failures, blocked cases or execution errors.

| Verification objective | Cases | Offline passed | Skipped | Local HMI + weights passed | Skipped |
|---|---:|---:|---:|---:|---:|
| [Installation and computational environment](tests/environment/) | 6 | 4 | 2 | 5 | 1 |
| [Data acquisition and connectivity](tests/acquisition/) | 7 | 0 | 7 | 2 | 5 |
| [Geometrical and spatial consistency](tests/geometry/) | 50 | 46 | 4 | 50 | 0 |
| [Feature identification and segmentation](tests/segmentation/) | 18 | 17 | 1 | 17 | 1 |
| [Scientific measurements and catalogue generation](tests/measurements/) | 21 | 21 | 0 | 21 | 0 |
| [Magnetic field modelling](tests/magnetic_modelling/) | 15 | 14 | 1 | 14 | 1 |
| [Reproducibility and operational reliability](tests/reliability/) | 47 | 47 | 0 | 47 | 0 |
| **Total** | **164** | **149** | **15** | **156** | **8** |

## Interpretation

The seven objectives cover 14 modules. All 164 dev13 case identifiers are retained. The HTML and JSON reports state the acceptance criteria for each case. The local HMI run includes recorded values in 64 cases. Parameterised cases count separately.

The second run used the original 1 July 2023 12:00 TAI continuum image, magnetogram and 17 HARP maps. All 50 geometry cases passed, including full-resolution registration within 0.5 pixel, area comparisons at five disc positions with absolute relative differences below 0.0001, and exact replay. The eight skips comprised five network stages and three CUDA checks. The published U-Net checkpoint passed SHA-256 verification, strict loading and a CPU forward pass on a controlled 64 × 64 intensity ramp. This probe exercised the network separately from the HMI geometry checks.

A previously retrieved JSOC export reproduced all 19 arrays and selected headers. Its file hashes differed, so the exact replay was skipped. This run had 155 passes, 9 skips and no failures. The offline base installation without PyTorch and PyArrow had 142 passes, 22 skips and no failures.

These results establish reproducibility for the tested inputs. Segmentation checks use controlled examples. Observational completeness and the accuracy of trained weights require independent validation.

[All cases](test-results/cases.md) · [Machine-readable evidence](test-results/README.md) · [Acquisition and reproduction notes](test-results/verification.md) · [Earlier verification reports](test-results/archive/)
