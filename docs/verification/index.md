# Verification

Check your installation, inspect recorded test-suite results, verify measurements on controlled inputs, and review known scientific limitations.

## Verification guide

| Step | Topic | What it covers |
| --- | --- | --- |
| [**1. Verification results**](../VERIFICATION.md) | Recorded suite outcomes | Recorded test outcomes across the 7 verification objectives (current suite: `165` cases), interpretation, and historical geometry checks. |
| [**2. Running the test suite**](../TESTING.md) | `ssc self-test` and `pytest` | Self-test modes (`--offline`, `--data-dir`, `--refresh`, `--suite`), report files, developer `pytest` suites, and optional raw-HMI or CUDA checks. |
| [**3. Checking measurements**](../gallery/02_validation.ipynb) | Controlled-input notebook | Worked checks for mask overlap, shift sensitivity, and surface-area calculations. |
| [**4. Known limitations**](../KNOWN_ISSUES.md) | Scope and caveats | Readiness summary, checkpoint constraints, pending scientific validation, preprocessing sensitivity, and untested regimes. |
| [**5. Parameter validation**](parameters.md) | Literature check tracker | Tracks all 70 catalogue columns and 36 optional potential-field parameters against published-study reproductions and automated tests. |

## What the evidence covers

| Evidence | What was checked | What remains open |
| --- | --- | --- |
| Controlled inputs | Known geometries, split thresholds, parent assignment, catalogue arithmetic, and analytic magnetic fields | Detection accuracy and physical realism on the Sun |
| Archived HMI data | File identity, registration, geometry, area estimators, and replay on one exposure | Behaviour across different dates, disc positions, and levels of activity |
| Released checkpoint | Digest, strict loading, and finite output on a controlled ramp | Training provenance, calibration, and performance against independent masks |
| Operational checks | Configuration, acquisition paths, interruption, and recovery | Remote service availability and hardware-specific checks skipped in each run |

The [Research workflow](../guide/index.md) illustrates real HMI measurements and the resulting products separately from the counted cases in [1. Verification results](../VERIFICATION.md).
