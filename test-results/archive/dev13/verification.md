# Acquisition and reproduction notes for dev13

The recorded Linux runs used [dev13 at c66d82d](https://github.com/gyengen/SheffieldSolarCatalog/commit/c66d82dcf4f669a210f270008ed84bbc8edadc36), before the Windows file flush and failure-location fixes.

## Comparing two exports

We obtained the [original files](https://github.com/cjing00923/Automated-Sunspot-Segmentation/tree/5e3658a389f2ac27c751eef303481dedc1645c8a/ssc_data/data) and confirmed all 19 SHA-256 digests against the pre-existing [inventory](../../../tests/data/hmi-20230701.json). We then compared a fresh JSOC export for 1 July 2023 12:00 TAI using the SSC downloader. Both full-suite runs used local input mode to keep retrieval separate from processing.

| Check | Original files | Fresh JSOC export |
|---|---:|---:|
| Original file SHA-256 matches | 19/19 | 0/19 |
| Exact arrays with matching NaN positions | 19/19 | 19/19 |
| Selected observing and geometry header matches | 19/19 | 19/19 |
| Full suite passed / skipped | 155 / 9 | 154 / 10 |

The maximum absolute pixel difference was zero for the continuum, LOS magnetogram and all 17 unscaled HARP maps. The image headers differed in checksums, comments and policy or licence text. Some HARP summary values also differed. Absolute changes reached 0.000008 for AREA_ACR and MSTDEV and 0.000001 for LATFWTNE and LATFWTPO in their recorded units. The [reference comparison](../../../tests/acquisition/) excludes those derived statistics. Applications using them should check them separately. Only the original files passed exact replay.

## Reproducing Table 2

Install the wheel with CPU PyTorch and PyArrow. Run outside the checkout with SSC_TEST_DATA unset. Point HMI_ROOT at the original 19 files, preserving their names and subdirectories.

```bash
ssc self-test --offline --out-dir offline
ssc self-test --data-dir "$HMI_ROOT" --out-dir local-hmi
```

For a new export, configure [JSOC access](../../../docs/CONFIGURATION.md) and run `ssc self-test --refresh`. The online stages depend on the service. In a separate missing-email acquisition run, one check failed with registration guidance and six were blocked. A cached run on the fresh files passed both local acquisition checks and skipped five online stages. An explicit unavailable CUDA device failed the device probe.

[Recorded runs](verification.json) · [Case index](cases.md) · [Testing guide](../../../TESTING.md)
