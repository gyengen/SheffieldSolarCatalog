# 1. Contents and shard layout

> **Under development:** Exact row counts, final file sizes, coverage totals, and provenance digests will be added when `catalog-v1.0` completes.

## Target release (`catalog-v1.0`)

| Property | Value |
| --- | --- |
| Coverage (UTC) | `2010-05-01` → `2026-12-01` (exclusive; last requested slot `2026-11-30 23:48 UTC`, Solar Cycles 24 & 25) |
| Cadence | `12` minutes (`726,960` requested slots) |
| Inputs | SDO/HMI `hmi.ic_45s`, `hmi.m_45s`, and `hmi.Mharp_720s` (NOAA-numbered HARPs only) |
| Software & schema | SSC `0.4.1`–`0.4.6` (science-compatible patch series; exact per-segment version recorded in provenance), `Schema 2.5` (pinned U-Net SHA-256 recorded in `manifest.json`) |
| Columns | All `69` feature-level columns (`columns="all"`) + active-region summaries |
| Canonical format | Zstd-compressed **Apache Parquet** only |

## Included tables

- **`ssc_spots_XXXX.parquet`**: equal-size shards of feature-level measurements (`continuum` and `magnetogram` channels across `whole_spot`, `umbra`, and `penumbra_only` masks). See [Data dictionary](../DATA_DICTIONARY.md#measurement-rows) for every column and unit.
- **`regions.parquet`**: SSC's built-in active-region summary table (one row per exposure × `noaa` × `harpnum`, including quiet patches with zero spots).
- **`regions_enriched.parquet`**: 28-column group-level table enriched from `whole_spot` rows with area-weighted centroids, centroid-spread bounds, and summary diagnostics (built directly by `ssc >= 0.4.3`, or post-run by [`explorer/scripts/enrich_regions.py`](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/explorer/scripts/enrich_regions.py) for earlier runs).
- **`coverage.parquet`**: completeness record for every requested UTC slot (`detections`, `no_spots`, `no_numbered_harp`, `missing_*`, `rejected_quality`, `failed`), with failure stage and flags.
- **`manifest.json`**: machine-readable metadata (`catalogue_version`, `schema_version`, `ssc_version`, `model_sha256`, `zenodo_doi`, and per-file UTC bounds, row counts, byte sizes, and SHA-256 checksums).

## Not included in `catalog-v1.0`

- **Image cutouts or FITS masks** (a separate, lower-cadence cutout release is planned later).
- **Potential-field extrapolation tables** (`magnetic_structure`, `potential_field`, `decay_index`).
- **Cross-time feature tracking** (`spot_id` is local to one exposure and `harpnum`).
- **Unnumbered HARPs** (only NOAA-numbered active regions are processed).

## Why equal-size shards?

Rather than splitting files by month or year (which produces tiny files at solar minimum and huge files at solar maximum), the spot table is written as **chronologically sorted, roughly equal-size Zstd Parquet shards** (~`1 GiB` each):

1. **Predictable downloads and memory use** for both researchers and automated scripts/AI agents.
2. **Platform compatibility:** Shards stay well below `2 GiB` for portable HTTP handling and stay inside Zenodo's `50 GB / 100 files` record limit (the catalogue is hosted on Zenodo only).
3. **Fast remote filtering:** Shards are strictly ordered by `(time, feature_id, obs_type)` with modest Parquet row groups (e.g. `50k–100k` rows), so tools such as DuckDB and PyArrow skip non-matching byte ranges via HTTP `Range` requests.

*(Note: because shard boundaries are size-based rather than calendar-based, a single shard may begin or end mid-day. Always read exact `start_utc` and `end_utc` ranges from `manifest.json`.)*

---

[Catalogue overview](index.md) · [Next: 2. Formats and downloads →](download.md)
