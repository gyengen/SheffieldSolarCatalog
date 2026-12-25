# 1. Verification results

Run `ssc self-test` to check your own installation (`--offline` skips acquisition; `--refresh` requests a fresh JSOC export) and open the generated `report.html`. See the [Verification overview](docs/verification/index.md) for what the evidence covers and its limits.

## Verification by objective

> **Snapshot note:** The recorded installed-wheel results below are from **SSC `0.2.0.dev14`** (164 cases across 7 objectives and 14 modules). Subsequent updates refined umbral separation to 15% relative contrast (`0.2.0.dev18`), added `ssc.download_model()` verification (`0.2.0.dev20`), removed the optional AGPL-3.0 YOLO check (`0.2.0.dev22`), added regression checks for indexed CUDA potential-field routing, magnetic column selection, and `resume()` preference handling (`0.2.0.dev23`), added soft umbral-floor checks (`0.2.0.dev28`), added active-region PIL and flux noise-invariance checks (`0.3.1.dev1`–`0.3.2.dev1`), and completed Phase 1 numerical verification across all 91 tracked scientific parameters—adding statistical moments, magnetic centroids/offsets, controlled neural probability diagnostics, and isolated + analytical potential-field profile checks (`0.4.0.dev4`, bringing the current suite to **174 cases**: 6 environment, 7 acquisition, 49 geometry, 20 segmentation, 24 measurements, 21 magnetic modelling, and 47 reliability cases). Run `ssc self-test` on your machine to verify the installed version directly.

Both recorded runs used Python 3.12.16 on Linux with CPU PyTorch and PyArrow. Neither had failures, blocked cases, or execution errors.

| Verification objective | Recorded cases (`dev14`) | Offline passed | Skipped | Local HMI + weights passed | Skipped |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Installation and computational environment](tests/environment/) | 6 | 4 | 2 | 5 | 1 |
| [Data acquisition and connectivity](tests/acquisition/) | 7 | 0 | 7 | 2 | 5 |
| [Geometrical and spatial consistency](tests/geometry/) | 50 *(now 49)* | 46 | 4 | 50 | 0 |
| [Feature identification and segmentation](tests/segmentation/) | 18 *(now 20)* | 17 | 1 | 17 | 1 |
| [Scientific measurements and catalogue generation](tests/measurements/) | 21 *(now 24)* | 21 | 0 | 21 | 0 |
| [Magnetic field modelling](tests/magnetic_modelling/) | 15 *(now 21)* | 14 | 1 | 14 | 1 |
| [Reproducibility and operational reliability](tests/reliability/) | 47 | 47 | 0 | 47 | 0 |
| **Total** | **164** *(now 174)* | **149** | **15** | **156** | **8** |

## Interpretation

- **How cases are counted:** The seven objectives span 14 modules; parameterised inputs count separately. A skip means that a case did not run in that environment (for example, CUDA checks on a CPU machine). Acceptance criteria and measured values are recorded in `report.html` and `report.json` (64 recorded measurements in the local HMI run).
- **Local HMI + weights run:** Used the original 1 July 2023 12:00 TAI continuum image, magnetogram, and 17 HARP bitmaps. All 50 geometry cases in the `dev14` run passed, including full-resolution registration within 0.5 pixel, area comparisons at five disc positions with absolute relative differences below $10^{-4}$, and exact replay. The 8 skips were 5 network stages and 3 CUDA checks. The published U-Net checkpoint passed SHA-256 verification, strict loading, and a CPU forward pass on a controlled 64 × 64 ramp (exercised separately from the HMI geometry checks).
- **Fresh JSOC export and base install:** A separately retrieved JSOC export reproduced all 19 decoded arrays (including NaN positions) and selected headers (`155` passed, `9` skipped, `0` failed; exact byte-hash replay was skipped because file hashes differed). A negative control perturbing `CRLN_OBS` by 0.25° in a disposable HARP bitmap failed the metadata check while keeping its pixel digest. A minimal offline install without PyTorch or PyArrow recorded `142` passed, `22` skipped, and `0` failed.
- **Scope:** These results establish numerical consistency and reproducibility on controlled inputs and one archived observation. Observational completeness and trained-model accuracy require independent validation.

## Historical numerical evidence

The earlier `dev8` geometry study compared the local spherical Jacobian and spherical-corner area estimators on five 32 × 32 HMI patches. Their relative differences were below 0.0005%, whereas the retired gradient-product estimator differed by +22.40% at latitude 35.21° and +199.39% at latitude 70.42°. Across ten numbered HARP footprints, the largest total-area difference between the two corrected estimators was 0.0141%. These are historical geometry checks, not independent segmentation validation or new release results. See the [original geometry evidence](https://github.com/gyengen/SheffieldSolarCatalog/blob/ec0307afe2e93eb0370914c344f6f221621c9867/docs/VALIDATION.md) for the formulae and inputs.

## Verification artefacts

- **Recorded snapshot artefacts (`0.2.0.dev14`):** [Combined JSON](test-results/verification.json) · [Offline JUnit](test-results/suites-offline.xml) · [Local HMI JUnit](test-results/suites-hmi.xml)
- **Historical archives:** [Case index](https://github.com/gyengen/SheffieldSolarCatalog/blob/01b4c732b8b857da61ffe167bc7362d22e0b1ad1/test-results/cases.md) · [Detailed acquisition notes](https://github.com/gyengen/SheffieldSolarCatalog/blob/01b4c732b8b857da61ffe167bc7362d22e0b1ad1/test-results/verification.md) · [Earlier verification reports](https://github.com/gyengen/SheffieldSolarCatalog/tree/ec0307afe2e93eb0370914c344f6f221621c9867/test-results/archive/)
