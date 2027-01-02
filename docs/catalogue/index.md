# Catalogue

> **Under development:** The first full 12-minute catalogue (`catalog-v1.0`, May 2010 to December 2026) is currently in production. The catalogue is hosted **exclusively on Zenodo** (GitHub Releases hosts `ssc` Python software releases only). A continuous 370-day preview ([**`catalog-v0.2`**](https://doi.org/10.5281/zenodo.25895431), [Zenodo record `25895431`](https://zenodo.org/records/25895431), concept DOI [`10.5281/zenodo.25895430`](https://doi.org/10.5281/zenodo.25895430), `2010-05-01 → 2011-05-06 UTC` exclusive, `551 MiB`) is live now and directly powers the Explorer.

The published **Sheffield Solar Catalog** dataset is a versioned, quality-controlled SDO/HMI sunspot and active-region archive released separately from the `ssc` Python library.

<div class="ssc-cat-stats" role="region" aria-label="Published catalogue size">
<div class="ssc-cat-stat-grid">
<div class="ssc-cat-stat"><strong>44,400</strong><span>12-min slots</span><small>41,264 resolved</small></div>
<div class="ssc-cat-stat"><strong>127</strong><span>Active regions</span><small>unique NOAA</small></div>
<div class="ssc-cat-stat"><strong>463,530</strong><span>Spot detections</span><small>whole spot</small></div>
<div class="ssc-cat-stat"><strong>2,284,856</strong><span>Feature rows</span><small>all masks &amp; channels</small></div>
</div>
<div class="ssc-cat-stats-note"><a href="https://doi.org/10.5281/zenodo.25895431">catalog-v0.2</a> preview · 1 May 2010 to 5 May 2011 UTC · <a href="https://zenodo.org/records/25895431">Zenodo record 25895431</a></div>
</div>

## Catalogue guide

| Page | What it covers |
| --- | --- |
| [**1. Contents and shard layout**](contents.md) | Date range, cadence, included tables, what is excluded, and why equal-size ~1 GiB Parquet shards are used. |
| [**2. Formats and downloads**](download.md) | Parquet-only policy, direct Zenodo download links &amp; SHA-256 checksums, and CSV/Excel-ready subsets via the explorer or DuckDB. |
| [**3. Reading and querying**](reading.md) | Copy-ready examples for DuckDB, PyArrow/pandas, and Polars, including how to avoid double-counting and handle missing/failed slots. |
| [**4. Versioning and release checks**](versioning.md) | Zenodo-only `catalog-vX.Y` version rules (separate from `ssc` `vX.Y.Z` GitHub/PyPI releases), `manifest.json` provenance, and automated verification. |

## Related pages

- [**Data dictionary**](../DATA_DICTIONARY.md): definitions, units, and flags for all 69 feature columns and active-region totals.
- [**Known issues**](../issues/index.md): scientific caveats, upstream `hmi.Mharp_720s` metadata mismatches, and acquisition notes.
- [**Static explorer**](../explorer/): opens the `catalog-v0.2` 12-min preview (`2010-05-01` to `2011-05-06` UTC) directly from Zenodo in the browser using DuckDB-Wasm HTTP `Range` requests, with full cadence/coverage statuses, CSV/Parquet export, live Helioviewer HMI imagery from `2010-12-06` onward, and a schematic solar disc for earlier dates. Previous preview datasets (`catalog-v0.1` and the Case Study 9 CSV sample) have been removed.
