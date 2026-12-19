# Acquisition and reproduction notes for dev14

The dev14 Linux runs reused the [two sets of FITS files retrieved for dev13](https://github.com/gyengen/SheffieldSolarCatalog/blob/ec0307afe2e93eb0370914c344f6f221621c9867/test-results/archive/dev13/verification.md). The published U-Net and YOLO assets both matched the registered byte sizes and SHA-256 values. Only U-Net was loaded. The 64 × 64 ramp checks execution and probability bounds. It supplies no accuracy estimate for real spots.

## Comparing two exports

We obtained the [original files](https://github.com/cjing00923/Automated-Sunspot-Segmentation/tree/5e3658a389f2ac27c751eef303481dedc1645c8a/ssc_data/data) and confirmed all 19 SHA-256 digests against the pre-existing [inventory](../tests/data/hmi-20230701.json). We then compared a separate JSOC export for 1 July 2023 12:00 TAI using the SSC downloader. Both full-suite runs used local input mode to keep retrieval separate from processing.

| Check | Original files | JSOC re-export |
|---|---:|---:|
| Original file SHA-256 matches | 19/19 | 0/19 |
| Exact arrays with matching NaN positions | 19/19 | 19/19 |
| Selected observing and geometry header matches | 19/19 | 19/19 |
| Full suite passed / skipped | 156 / 8 | 155 / 9 |

The maximum absolute pixel difference was zero for the continuum, LOS magnetogram and all 17 unscaled HARP maps. The image headers differed in checksums, comments and policy or licence text. Some HARP summary values also differed. Absolute changes reached 0.000008 for AREA_ACR and MSTDEV and 0.000001 for LATFWTNE and LATFWTPO in their recorded units. The [reference comparison](../tests/acquisition/) excludes those derived statistics. Applications using them should check them separately. Only the original files passed exact replay.

## Standalone geometry

Running `ssc self-test --suite geometry --data-dir PATH` on the re-export produced 49 passes and one skip, matching the geometry section of the complete run. The same raw replay case also skipped under direct pytest. The original observation passed all 50 geometry checks in the complete run.

A negative control changed CRLN_OBS by 0.25 degrees in a disposable copy of the HARP 9729 bitmap. The standalone run reported 49 passes and one failure. The affected file retained its pixel digest and failed the metadata comparison. The control is excluded from Table 2.

## Reproducing Table 2

Install the wheel with CPU PyTorch and PyArrow. Run outside the checkout with SSC_TEST_DATA unset. Use an empty model cache for the offline run. Set WEIGHTS to the absolute path of [unet_model.pth](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/models-2026-12-15) and point HMI_ROOT at the original 19 files, preserving their names and subdirectories.

```bash
unset SSC_UNET_CHECKPOINT SSC_UNET_MODEL_SHA256
export SSC_MODEL_CACHE_DIR="$(mktemp -d)"
ssc self-test --offline --out-dir offline
export SSC_UNET_CHECKPOINT="$WEIGHTS"
ssc self-test --data-dir "$HMI_ROOT" --out-dir local-hmi
```

For a new export, configure [JSOC access](../docs/CONFIGURATION.md) and run `ssc self-test --refresh`. The online stages depend on the service. In the previous dev13 missing-email acquisition run, one check failed with registration guidance and six were blocked. A cached run on the fresh files passed both local acquisition checks and skipped five online stages. An explicit unavailable CUDA device failed the device probe.

[Recorded runs](verification.json) · [Case index](cases.md) · [Testing guide](../TESTING.md)
