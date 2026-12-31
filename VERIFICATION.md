# 1. Verification results

Run `ssc self-test` to check your own installation (`--offline` skips acquisition; `--refresh` requests a fresh JSOC export) and open the generated `report.html`. See the [Verification overview](docs/verification/index.md) for what the evidence covers and its limits.

## Verification by objective (`0.4.0rc1`)

Recorded from clean wheel installs of **SSC `0.4.0rc1`** on **26 December 2026** (Python 3.12.16, Linux x86_64; **174 cases** across 7 objectives and 14 modules). Both runs finished with **zero failures, zero blocked cases, and zero execution errors**.

| Verification objective | Cases | Offline + CPU PyTorch, PyArrow & weights (passed / skipped) | Base install offline (passed / skipped) |
| --- | ---: | ---: | ---: |
| [Installation and computational environment](tests/environment/) | 6 | 5 / 1 | 3 / 3 |
| [Data acquisition and connectivity](tests/acquisition/) | 7 | 0 / 7 | 0 / 7 |
| [Geometrical and spatial consistency](tests/geometry/) | 49 | 45 / 4 | 45 / 4 |
| [Feature identification and segmentation](tests/segmentation/) | 20 | 19 / 1 | 17 / 3 |
| [Scientific measurements and catalogue generation](tests/measurements/) | 24 | 24 / 0 | 23 / 1 |
| [Magnetic field modelling](tests/magnetic_modelling/) | 21 | 20 / 1 | 19 / 2 |
| [Reproducibility and operational reliability](tests/reliability/) | 47 | 47 / 0 | 47 / 0 |
| **Total** | **174** | **160 / 14** | **154 / 20** |

> **Current suite (`0.4.6`, 192 cases):** Patch releases `0.4.1`–`0.4.6` added 18 automated tests (`measurements`: `24 → 26`; `magnetic_modelling`: `21 → 22`; `reliability`: `47 → 62` for `url-tar`, `batch_size`, per-series retries, compatible patch resume, quiet-Sun confirmation, and empty-JSON poll fail-fast cap). The `0.4.0rc1` table and linked artefacts above remain the last full clean-wheel snapshot; CI runs all 192 cases on every pull request and release, and the full clean-wheel artefacts will be refreshed on the next minor release.

## Interpretation

- **Offline + CPU PyTorch, PyArrow & pinned weights (`160` passed, `14` skipped; `189` recorded measurements):** Ran with `torch 2.16.0+cpu`, `pyarrow 27.0.0`, and the published U-Net checkpoint (which passed SHA-256 verification, strict loading, and CPU forward-pass checks). The 14 skips were strictly environmental or offline scope: **7** JSOC network acquisition stages (`--offline`), **4** full-disc 19-file HMI FITS slot checks (require `--data-dir` or live JSOC acquisition), and **3** CUDA checks on a CPU-only machine. On the same installed wheel, `ssc example` → `ssc verify` → `ssc replay` → `ssc verify` passed all 12 archive checks with zero errors.
- **Base install offline (`154` passed, `20` skipped; `180` recorded measurements):** Installed without PyTorch or PyArrow. The 6 additional skips are the expected optional-dependency cases (PyTorch/checkpoint environment checks, U-Net inference checks, and Parquet export checks).
- **Automated CI coverage (`0.4.0rc1`):** Every pull request runs `pytest` + lint/format checks on Linux, installed-wheel verification across Python 3.10–3.13, and installed-wheel portability checks on macOS and Windows.
- **Checks not executed in this snapshot:** Live JSOC acquisition (`7` cases), full 19-file local HMI FITS registration/replay (`4` cases), and CUDA GPU parity (`3` cases) were not re-run in this offline CPU-only environment. Run `ssc self-test` with a registered `JSOC_EMAIL` (or `--data-dir` pointing to a complete 1 July 2023 HMI slot) and a CUDA-capable GPU to exercise them directly.
- **Scope:** These results establish numerical consistency, schema compliance, and reproducibility on controlled inputs and archived reference fixtures. Observational completeness and trained-model accuracy require independent validation (see [3. Parameter verification and scientific evidence](docs/verification/parameters.md)).

## Historical reference checks

- **Local 19-file HMI + fresh JSOC export (`0.2.0.dev14`, 18 December 2026):** Using the original 1 July 2023 12:00 TAI continuum image, magnetogram, and 17 HARP bitmaps, all 50 geometry cases in the `dev14` suite passed (`156` passed, `8` skipped, `0` failed; full-resolution registration within 0.5 pixel, five-patch area agreement below $10^{-4}$, and exact replay). A fresh JSOC export reproduced all 19 decoded arrays and selected headers (`155` passed, `9` skipped, `0` failed; exact byte-hash replay skipped because file hashes differed), and a negative control perturbing `CRLN_OBS` by 0.25° failed the metadata check as expected.
- **Area estimator geometry study (`0.2.0.dev8`):** Compared the local spherical Jacobian and spherical-corner area estimators on five 32 × 32 HMI patches (relative differences below 0.0005%, versus +22.40% at 35.21° and +199.39% at 70.42° for the retired gradient-product estimator; largest total-area difference 0.0141% across ten numbered HARP footprints). See the [original geometry evidence](https://github.com/gyengen/SheffieldSolarCatalog/blob/ec0307afe2e93eb0370914c344f6f221621c9867/docs/VALIDATION.md) for the formulae and inputs.

## Verification artefacts

- **Current snapshot (`0.4.0rc1`, 26 December 2026):** [Combined JSON](test-results/verification.json) · [Offline + PyTorch/PyArrow JUnit](test-results/suites-offline.xml) · [Base install offline JUnit](test-results/suites-base-offline.xml)
- **Historical archives:** [Local HMI JUnit (`0.2.0.dev14`)](test-results/suites-hmi.xml) · [Case index (`0.2.0.dev14`)](https://github.com/gyengen/SheffieldSolarCatalog/blob/01b4c732b8b857da61ffe167bc7362d22e0b1ad1/test-results/cases.md) · [Detailed acquisition notes (`0.2.0.dev14`)](https://github.com/gyengen/SheffieldSolarCatalog/blob/01b4c732b8b857da61ffe167bc7362d22e0b1ad1/test-results/verification.md) · [Earlier verification reports](https://github.com/gyengen/SheffieldSolarCatalog/tree/ec0307afe2e93eb0370914c344f6f221621c9867/test-results/archive/)
