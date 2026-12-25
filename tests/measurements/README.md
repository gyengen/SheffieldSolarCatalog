# Scientific measurements and catalogue generation

Can a user trace a measurement back to the correct feature and recover it after export?

## Method

Use prescribed shapes, intensity distributions and signed magnetic samples to check flux, absolute-flux-weighted magnetic centroids and offsets, population statistical moments (skewness and excess kurtosis), areas and contrast. Verify parent identifiers, empty catalogues, missing data and selected columns when saving and reopening products.

## Reference and acceptance criteria

For prescribed fields the signed flux must equal the algebraic sum of the polarities, unsigned flux the sum of their magnitudes, magnetic centroids and offsets the analytical flux-weighted positions, and population moments analytical values and SciPy references (`bias=True`) within `1e-12` (staying undefined for constant arrays, zero unsigned flux, or fewer than 4 finite pixels). Reopened catalogues must retain the expected identifiers, counts, units and selected columns. Optional Parquet checks require PyArrow.

## Limits

Controlled pixel values isolate calculation and export errors. They cannot establish field calibration, segmentation accuracy or agreement with an external catalogue.

## Run this category

Run from the repository root with `python -m pytest tests/measurements -v -ra`.

- [Feature catalogue](test_feature_catalogue.py)
- [Measurements and exports](test_measurements_and_exports.py)

[All objectives](../README.md) · [Test requirements](../../TESTING.md)
