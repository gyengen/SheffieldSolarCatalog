# Data acquisition and connectivity

Can this installation obtain and read the reference observation?

Run `ssc self-test --suite acquisition` with a registered JSOC address. The six cases check email syntax, service connectivity, registration, series discovery, export and FITS integrity. The reference is 1 July 2023 at 12:00 TAI. The 19 downloaded files must match the [saved digests](../data/hmi-20230701.json). A new export may have different header bytes. A checksum mismatch fails the integrity check and blocks exact replay. Three geometry checks can still use a structurally valid observation.

With `--data-dir PATH`, only integrity runs. A local slot must have one 4096 × 4096 continuum and magnetogram pair and matching HARP bitmaps. The geometry suite separately checks the original observation against the archived hashes. With `--offline` alone or ordinary pytest, acquisition is skipped. Live access depends on JSOC and does not establish segmentation accuracy.

[All suites](../README.md)
