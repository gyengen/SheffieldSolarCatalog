# SSC Verification

Run `ssc self-test` to check your installation. Use `--offline` to skip acquisition or `--refresh` to request a new JSOC export. Open the reported HTML file to review capabilities and expand individual modules.

## What the evidence covers

| Evidence | What was checked | What remains open |
| --- | --- | --- |
| Controlled inputs | Known geometries, split thresholds, parent assignment, catalogue arithmetic and analytic magnetic fields | Detection accuracy and physical realism on the Sun |
| Archived HMI data | File identity, registration, geometry, area estimators and replay on one exposure | Behaviour across different dates, disc positions and levels of activity |
| Released checkpoint | Digest, strict loading and finite output on a controlled ramp | Training provenance, calibration and performance against independent masks |
| Operational checks | Configuration, acquisition paths, interruption and recovery | Remote service availability and hardware-specific checks skipped in each run |

The [worked HMI examples](docs/gallery/index.md#real-hmi-observation) process the archived exposure with the trained U-Net. They illustrate the resulting products separately from the counted cases below.

## Table 2. Verification by objective

The recorded results below are for SSC 0.2.0.dev14, not the current development version. Each column pair represents a separate installed-wheel run. Both used Python 3.12.16 on Linux with CPU PyTorch and PyArrow. Neither had failures, blocked cases or execution errors.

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

The seven objectives cover 14 modules. Each column pair describes the same 164 cases. A skip means that the case did not establish a result in that environment. The HTML and JSON reports state the acceptance criteria for each case. The local HMI run includes recorded values in 64 cases. Parameterised cases count separately.

The second run used the original 1 July 2023 12:00 TAI continuum image, magnetogram and 17 HARP maps. All 50 geometry cases passed, including full-resolution registration within 0.5 pixel, area comparisons at five disc positions with absolute relative differences below 0.0001, and exact replay. The eight skips comprised five network stages and three CUDA checks. The published U-Net checkpoint passed SHA-256 verification, strict loading and a CPU forward pass on a controlled 64 × 64 intensity ramp. This probe exercised the network separately from the HMI geometry checks.

A previously retrieved JSOC export reproduced all 19 arrays and selected headers. Its file hashes differed, so the exact replay was skipped. This run had 155 passes, 9 skips and no failures. All 19 decoded arrays matched exactly, including NaN positions. A negative control changing CRLN_OBS by 0.25 degrees in a disposable HARP bitmap failed the metadata comparison while retaining its pixel digest. The offline base installation without PyTorch and PyArrow had 142 passes, 22 skips and no failures.

These results establish reproducibility for the tested inputs. Segmentation checks use controlled examples. Observational completeness and the accuracy of trained weights require independent validation.

## Historical numerical evidence

The earlier Dev8 geometry study compared the local Jacobian and spherical-corner area estimators on five 32 × 32 HMI patches. Their relative differences were below 0.0005%; the earlier gradient-product estimator differed by +22.40% at latitude 35.21° and +199.39% at latitude 70.42°. On ten numbered HARP footprints the largest total-area difference between the two corrected estimators was 0.0141%. These are historical geometry checks, not independent segmentation validation or new Dev20 results. See the [original evidence](https://github.com/gyengen/SheffieldSolarCatalog/blob/ec0307afe2e93eb0370914c344f6f221621c9867/docs/VALIDATION.md) for the formulae, inputs and reproduction links.

[Combined JSON](test-results/verification.json) · [Offline JUnit](test-results/suites-offline.xml) · [Local HMI JUnit](test-results/suites-hmi.xml) · [Historical case index](https://github.com/gyengen/SheffieldSolarCatalog/blob/01b4c732b8b857da61ffe167bc7362d22e0b1ad1/test-results/cases.md) · [Detailed acquisition evidence](https://github.com/gyengen/SheffieldSolarCatalog/blob/01b4c732b8b857da61ffe167bc7362d22e0b1ad1/test-results/verification.md) · [Earlier verification reports](https://github.com/gyengen/SheffieldSolarCatalog/tree/ec0307afe2e93eb0370914c344f6f221621c9867/test-results/archive/)
