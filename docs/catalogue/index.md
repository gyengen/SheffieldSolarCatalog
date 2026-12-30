# Catalogue

> **Under development:** The first full 12-minute catalogue (`catalog-v1.0`, May 2010 – December 2026) is currently in production. An early real 12-minute preview ([**`catalog-v0.1`**](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/catalog-v0.1), `2010-05-11 → 2010-05-21 UTC`, `0.15 MiB`) is live now for testing.

The published **Sheffield Solar Catalog** dataset is a versioned, quality-controlled SDO/HMI sunspot and active-region archive released separately from the `ssc` Python library.

<div class="ssc-cat-stats" role="region" aria-label="Published catalogue size">
<div class="ssc-cat-stat-grid">
<div class="ssc-cat-stat"><strong>1,200</strong><span>12-min slots</span><small>944 resolved</small></div>
<div class="ssc-cat-stat"><strong>3</strong><span>Active regions</span><small>unique NOAA</small></div>
<div class="ssc-cat-stat"><strong>76</strong><span>Spot detections</span><small>whole spot</small></div>
<div class="ssc-cat-stat"><strong>25,768</strong><span>Data points</span><small>non-null values</small></div>
</div>
<div class="ssc-cat-stats-note"><a href="https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/catalog-v0.1">catalog-v0.1</a> preview · 11 to 20 May 2010 UTC · updated per release</div>
</div>

## Catalogue guide

| Page | What it covers |
| --- | --- |
| [**1. Contents and shard layout**](contents.md) | Date range, cadence, included tables, what is excluded, and why equal-size ~1 GiB Parquet shards are used. |
| [**2. Formats and downloads**](download.md) | Parquet-only distribution policy, getting CSV/Excel-ready subsets via the explorer or DuckDB, Zenodo/GitHub Release downloads, and checksum checks. |
| [**3. Reading and querying**](reading.md) | Copy-ready examples for DuckDB, PyArrow/pandas, and Polars, including how to avoid double-counting and handle missing/failed slots. |
| [**4. Versioning and release checks**](versioning.md) | `catalog-vX.Y` version rules (separate from `ssc` `vX.Y.Z` releases), `manifest.json` provenance, and automated release verification. |

## Related pages

- [**Data dictionary**](../DATA_DICTIONARY.md): definitions, units, and flags for all 69 feature columns and active-region totals.
- [**Known issues**](../issues/index.md): scientific caveats, upstream `hmi.Mharp_720s` metadata mismatches, and acquisition notes.
- [**Static explorer**](../explorer/): opens the real `catalog-v0.1` 12-min preview (`2010-05-11` to `2010-05-21`) by default in the browser with full cadence/coverage statuses, CSV export, and a schematic solar disc (Helioviewer HMI imagery starts `2010-12-06`). Use the built-in switcher or [`?manifest=./data/manifest.json`](../explorer/?manifest=./data/manifest.json) to view the Case Study 9 multi-cycle sample (`2010–2025`, with live Helioviewer HMI imagery).
