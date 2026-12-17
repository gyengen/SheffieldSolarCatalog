# Data acquisition and connectivity

Run `ssc self-test --suite acquisition --refresh` with a [registered address](../../docs/CONFIGURATION.md). The [seven stages](test_data_acquisition.py) check email syntax, connectivity, registration, series discovery, export, FITS integrity and reference agreement. A failed stage blocks its dependants. Ordinary pytest and offline runs skip acquisition.

A local run with `--data-dir PATH` skips the five online stages. It requires one 4096 × 4096 continuum and magnetogram pair and corresponding HARP bitmaps. For 1 July 2023 at 12:00 TAI, SSC also checks the [19 reference files](../data/hmi-20230701.json) against pinned pixel and metadata hashes. Other local observations skip this comparison.

The [fingerprint routine](../../ssc/verification/acquisition.py) hashes shape and row-major little-endian float64 values, normalising NaNs and signed zero. HARP codes are read unscaled. A separate digest covers selected timing, instrument, WCS, solar geometry, HARP identification and bitmap scaling headers. Additional derived HARP statistics, comments and export policy may differ. The comparison covers only these inputs.

The exact replay check in geometry still requires every original file digest. A re-export with different bytes can pass the pixel and header comparison while skipping exact replay. See the [measured differences](../../test-results/verification.md). A successful online comparison enables cache reuse. Use `--refresh` for a new live check.

[All suites](../README.md)
