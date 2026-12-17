# Verification suites for SSC 0.2.0.dev10

See the [current five-suite verification results](test-results/verification.md) for the 139-case installed-wheel assessment. The earlier records below retain their original scope and module names.

# Verification of Sheffield Solar Catalog 0.2.0.dev8

> The dev8 evidence below predates checkpoint receipt. For dev9 see the [model guide](docs/MODEL_RELEASE.md) and the new release notes. The baseline remains available for comparison.

14 December 2026 · Linux · Python 3.12 · 133 test cases

| Environment | Passed | Skipped | Failed |
|---|---:|---:|---:|
| Clean installation with development dependencies | 123 | 10 | 0 |
| Full-resolution HMI files, CPU PyTorch and PyArrow | 131 | 2 | 0 |

The clean installation omitted four raw HMI cases, four PyTorch cases and two Parquet cases. The full run skipped only the two CUDA checks because no GPU was available. Both reports record test timing and skip reasons. Machine names have been removed.

## Interpretation

- **Umbra separation.** The synthetic reference circle contains 109 dark pixels within 697 whole-spot pixels. The foreground K-means procedure recovered all 109 in that fixture. The legacy comparator also recovered the circle. The suite checks exact threshold boundaries, multiple cores, quiet and unsplit components, missing values and the area partition for resolved spots.
- **Real HMI data.** The observation contains a continuum image, magnetogram and 17 HARP bitmaps. Ten HARPs have NOAA numbers. The tests check registration, the angular surface integral, regional radial-field conversion and one real patch modelled at 0, 2 and 10 Mm. To stress the intensity split without a trained checkpoint, a separate test uses a simple threshold to provide provisional outer masks. The real-image trial supports software checks only.
- **Reproduction.** Both notebooks passed format validation and all 11 code cells executed in IPython using isolated working directories. The synthetic reference run completed with zero gaps, six measurement rows and 18 successful integrity checks including raw inputs. The distributed sample contains the public products. Replaying its configuration regenerates the private index and synthetic inputs.
- **Limits.** The trained U-Net checkpoint, independent solar boundary annotations, a live JSOC acquisition and CUDA computation were unavailable for these measurements. The tests establish no recognition accuracy, magnetic calibration or GPU speed-up. Review the [publication evidence](docs/PUBLICATION.md) before citing numerical results.

See the [per-test results](test-results/README.md) and [testing instructions](TESTING.md).

## Sensitivity to domain size

[The benchmark](benchmarks/domain_sensitivity.py) uses the same synthetic Gaussian bipole in three increasingly large zero-filled domains, each with the normal FFT padding. Run it with python -m benchmarks.domain_sensitivity. Comparing 65 and 257 Mm widths, central horizontal field strength differed by about 0.04% at 1 Mm and 27% at 60 Mm, using the widest domain as the reference. These are case-specific numerical differences. See [the results](benchmarks/domain-sensitivity.json). Check margin sensitivity on each scientific use case.
