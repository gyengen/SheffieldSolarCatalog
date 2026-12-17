# Acquisition and reproduction notes for dev12

## Live JSOC acquisition

On 17 December 2026 a live acquisition run passed email configuration, connectivity, registration, observation discovery and the HMI export. The 19 downloaded files formed a readable full-resolution observation. **None of the 19 SHA-256 values matched the archived set.** File identity therefore failed. This difference alone cannot establish whether pixel values, metadata or both changed.

SSC retains the [original reference hashes](../../../tests/data/hmi-20230701.json). A structurally usable export with different hashes can still exercise registration, magnetic modelling and intensity screening. The report marks the exact replay as blocked. Reproduction requires the original files. The runner never replaces the archived reference.

## Missing email

The default command without a registered address configured produced one failure, five blocked acquisition steps, four blocked HMI tests, two CUDA skips and 143 passes. The report included the JSOC registration link and setup instructions.

## Reproducing Table 2

Install the wheel with CPU PyTorch and PyArrow. Run these commands outside the source checkout. Leave `SSC_TEST_DATA` unset for the first run. For the second, set HMI_ROOT to the directory containing the full-resolution 1 January 2012 01:00 TAI continuum image, magnetogram and 16 HARP bitmaps.

```bash
ssc self-test --offline --out-dir offline
ssc self-test --data-dir "$HMI_ROOT" --out-dir local-hmi
```

Compare [recorded inputs and outcomes](verification.json) and the [case index](cases.md). The [archived dev11 inventory](../dev11/verification.json) associates the same local HMI digests with their original file names. Raw FITS are external to the wheel. The [testing guide](../../../TESTING.md) describes the six suites, optional dependencies and selection of single cases.
