# Verification

Check your installation, inspect recorded test-suite results, review known scientific limitations, and inspect numerical verification and literature evidence across all 91 tracked parameters.

## Verification guide

| Step | Topic | What it covers |
| --- | --- | --- |
| [**1. Verification results**](../../VERIFICATION.md) | Recorded suite outcomes | Recorded test outcomes across the 7 verification objectives (current suite: `174` cases), interpretation, and historical geometry checks. |
| [**2. Running the test suite**](../../TESTING.md) | `ssc self-test` and `pytest` | Self-test modes (`--offline`, `--data-dir`, `--refresh`, `--suite`), report files, developer `pytest` suites, and optional raw-HMI or CUDA checks. |
| [**3. Known limitations**](../KNOWN_ISSUES.md) | Scope and caveats | Readiness summary, checkpoint constraints, pending scientific validation, preprocessing sensitivity, and untested regimes. |
| [**4. Parameter verification and scientific evidence**](parameters.md) | Parameter evidence register | Tracks all 91 checkable SSC parameters (`55` catalogue + `36` optional potential-field) across complementary evidence: literature sanity checks (`40`), equivalent checks (`16`), and automated numerical verification (`35`). |
| [**5. Dark-umbra U-Net dropout**](../issues/dark-umbra-dropout.md) | Segmentation failure mode & mitigation | Why the pre-trained U-Net drops very dark umbral cores, how SSC's `soft_25_35` input uplift prevents it, and caveats for standalone weight use. |
| [**6. Limitations of magnetic field extrapolation**](../issues/magnetic-extrapolation.md) | Experimental model boundaries | Current-free planar FFT assumptions, viewing-angle selection criteria, and why LOS extrapolations cannot reconstruct shear or free energy. |
| [**7. Early-mission HMI HARP header rotation mismatch**](../issues/mharp-header-rotation.md) | Upstream JSOC metadata issue | Intermittent `+0.06909°` `CROTA2`/`CRVAL` mismatch in 2010–2012 `hmi.Mharp_720s` headers, prevalence estimate, and why affected slots are marked `failed`. |

## What the evidence covers

| Evidence | What was checked | What remains open |
| --- | --- | --- |
| Controlled inputs | Known geometries, split thresholds, parent assignment, catalogue arithmetic, and analytic magnetic fields | Detection accuracy and physical realism on the Sun |
| Archived HMI data | File identity, registration, geometry, area estimators, and replay on one exposure | Behaviour across different dates, disc positions, and levels of activity |
| Released checkpoint | Digest, strict loading, and finite output on a controlled ramp | Training provenance, calibration, and performance against independent masks |
| Operational checks | Configuration, acquisition paths, interruption, and recovery | Remote service availability and hardware-specific checks skipped in each run |

The [Research workflow](../guide/index.md) illustrates real HMI measurements and the resulting products separately from the counted cases in [1. Verification results](../../VERIFICATION.md).
