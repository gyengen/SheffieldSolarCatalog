# Section 6. Software verification

We grouped the Sheffield Solar Catalog (SSC) verification suite by the scientific or computational question each test addresses (Table 2). The suite comprised 139 independently selectable cases across 11 modules. Each parameter combination counted as one case. Several cases therefore tested the same numerical property under different conditions.

We ran the tests against an installed SSC 0.2.0.dev11 wheel on Linux with Python 3.12.16 and CPU-only PyTorch 2.6.0. With the bundled reference data, 133 cases passed and six were skipped. Adding a full-resolution SDO/HMI continuum image, line-of-sight magnetogram and HARP bitmaps from 1 January 2012 at 01:00 TAI enabled three further cases. All 136 executed cases passed. Two checks required CUDA hardware, and one required the original 1 July 2023 files to reproduce the archived reference data.

**Table 2. Verification of SSC by objective.** Each column pair describes a separate run of the same suite. Both runs had zero failures and zero errors in every category.

| Verification objective | Cases | Bundled data passed | Skipped | With HMI passed | Skipped |
|---|---:|---:|---:|---:|---:|
| Geometrical and spatial consistency | 50 | 46 | 4 | 49 | 1 |
| Feature identification and segmentation | 18 | 17 | 1 | 17 | 1 |
| Scientific measurements and catalogue generation | 21 | 21 | 0 | 21 | 0 |
| Magnetic field modelling | 15 | 14 | 1 | 14 | 1 |
| Reproducibility and operational reliability | 35 | 35 | 0 | 35 | 0 |
| **Total** | **139** | **133** | **6** | **136** | **3** |

The full-disc registration tests required alignment within 0.5 pixel. At five disc positions, relative differences between two surface-area calculations were below 0.0001 for each 32 × 32 pixel region. The other two additional checks exercised potential-field modelling and umbral peak screening on real intensities with proxy masks. We assigned all three integration cases to geometry because they share the registered observation. The suite also checked two-cluster separation against exhaustive minimisation, catalogue exports against known feature relationships, potential fields against analytical solutions, and reproducibility through verification and replay. These checks establish implementation consistency under the tested conditions. Estimating detection completeness or bias in individual solar measurements requires independent observational validation.

## Reproduction and audit record

Run date 17 December 2026. SSC 0.2.0.dev11 was compared with the original 0.2.0.dev10 wheel at base revision `1a2f79d87a0212962ed04d6a34849fa549baaf7b`. The original and reorganised suites produced identical bundled-data outcomes for every case after mapping module names. Nine modules were unchanged byte for byte. Two required only adjustments to the paths used to locate fixtures. Shared data, production code and workflow files were unchanged.

Follow the [installed-wheel instructions](../../../tests/README.md) and [dependency guide](../../../TESTING.md). From the external test directory, run the following commands. For the second run, set HMI_ROOT to the directory containing the obs and harp subdirectories matching the input hashes in the JSON record. The raw images are external to the distribution.

```bash
unset SSC_TEST_DATA
python -m pytest tests -q -ra --junitxml=offline-local.xml
SSC_TEST_DATA="${HMI_ROOT:?Set HMI_ROOT to the HMI data directory}" python -m pytest tests -q -ra --junitxml=hmi-local.xml
```

The [case inventory](verification.json) and [readable case index](cases.md) connect recorded pytest IDs to current names. The inventory includes original IDs, outcomes, skip reasons, input SHA-256 hashes and package versions. The [bundled-data JUnit report](suites-offline.xml) and [HMI JUnit report](suites-hmi.xml) retain per-case timings. Hostnames were removed and test paths made relative. Each run emitted one AnyIO pytest plugin deprecation warning concerning CallSpec2. The local runs cover Python 3.12 only. The hosted GitHub Actions matrix also includes Python 3.10 and 3.13.
