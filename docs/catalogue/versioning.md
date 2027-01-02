# 4. Versioning and release checks

> **Under development:** Automated release checks are available via `explorer/scripts/verify_catalogue.py`. Preview release **`catalog-v0.2`** is live on Zenodo (`10.5281/zenodo.25895431`); `catalog-v1.0` is reserved for the complete 16.6-year archive.

## Separate hosting and versioning

Catalogue data releases are versioned **independently** of the `ssc` Python package and hosted exclusively on **Zenodo**:

| Release type | Version format | Where hosted | Triggers PyPI publish? |
| --- | --- | --- | --- |
| Software (`ssc` library) | **`vX.Y.Z`** (e.g. `v0.4.6`) | GitHub Releases & PyPI | Yes (`.github/workflows/release.yml` matches `v*`) |
| Catalogue (Parquet archive) | **`catalog-vX.Y`** (e.g. `catalog-v0.2`, `catalog-v1.0`) | **Zenodo only** (concept DOI [`10.5281/zenodo.25895430`](https://doi.org/10.5281/zenodo.25895430)) | **No** |

## Catalogue version rules

- **`catalog-v0.x`**: phased pre-release previews (partial milestones) used to validate the explorer, packaging, and checksum pipeline while `catalog-v1.0` runs.
- **`catalog-v1.0`**: first complete public release of the 16.6-year, 12-minute SDO/HMI catalogue.
- **Major bump (`catalog-v2.0`, `v3.0`, …)**: any **full rerun** (for example, a new segmentation model, changed measurement definition, new cadence, breaking schema change, or full reprocessing).
- **Minor bump (`catalog-v1.1`, `v1.2`, …)**: a **small targeted fix** (for example, reprocessing specific missing/failed slots, regenerating `regions_enriched.parquet` or `manifest.json`, or fixing metadata). Each minor release records which shards changed and which stayed byte-identical.

## Provenance stored in `manifest.json`

Every release bundles a `manifest.json` recording:

- `catalogue_version`, `schema_version`, `ssc_version`, `model_sha256`, `generated_utc`, `zenodo_doi`, and `data_base_url`
- For each file: `name`, `role` (`spots`, `regions_enriched`, `regions`, `coverage`), `start_utc`, `end_utc`, `rows`, `row_groups`, `bytes`, and `sha256`

## Automated release check (`verify_catalogue.py`)

Before publishing any `catalog-v*` release on Zenodo (on HPC right after merging shards, and when checking a downloaded archive), run:

```bash
python3 explorer/scripts/verify_catalogue.py \
  --dir /path/to/catalogue_release \
  --expected-version catalog-v1.0 \
  --cadence-min 12 \
  --strict-release
```

For minor updates (`catalog-v1.1`, …), pass `--compare-manifest /path/to/previous/manifest.json` to report byte-identical, changed, added, and removed files.

### What it verifies

1. **Manifest and integrity:** Required metadata present, no duplicate or malformed entries, exact `bytes`, `row_groups`, `start_utc`/`end_utc`, and `sha256` match, and no stray unlisted `.parquet` files sit in the release directory.
2. **Parquet format and schema:** `zstd` compression across every row group, exact canonical Arrow schemas (`69` spot columns, `28` `regions_enriched` columns, `11` `regions` columns) with `timestamp[us, tz=UTC]` for `time`, finite values in all float columns, and zero nulls in core ID columns (`spot_key`, `feature_id`, `time`, `noaa`, `harpnum`, `obs_type`, `feature`).
3. **Ordering, uniqueness, and repository limits:** Non-decreasing `time` within and across consecutive shards, zero duplicate `spot_key` values (optional `--skip-dup-keys` for low-RAM checks), every shard `< 2 GiB` (portability guard), and total archive size/count within Zenodo's `50 GB / 100 files` limit.
4. **Cross-table invariants and coverage:** Consistency across `regions.parquet`, `regions_enriched.parquet`, `whole_spot` continuum counts in spot shards, and `coverage.parquet` (`stale == 0`, valid statuses, strict file-order timestamp monotonicity, zero duplicate slots, uniform cadence when `--cadence-min` is supplied). In `--strict-release` mode, zero `pending` slots, a finalised Zenodo DOI, and `is_demo = false` are required.
5. **Version and diff check:** Asserts `catalogue_version` matches `--expected-version`, and diffs checksums against a previous `manifest.json` when supplied.

*(Exit code `0` means all checks passed; non-zero means at least one check failed.)*

## Release history

| Version | Status | Notes |
| --- | --- | --- |
| `catalog-v0.1` | *Removed / withdrawn* | Earlier single-chunk GitHub Release (`chunk_0002`, `2010-05-11 → 2010-05-21 UTC`, `0.15 MiB`, `ssc 0.4.1`). Deleted after catalogue hosting moved exclusively to Zenodo. |
| [`catalog-v0.2`](https://doi.org/10.5281/zenodo.25895431) | *Pre-release (active Explorer preview)* | `chunk_0001..chunk_0037` (`2010-05-01 → 2011-05-06 UTC` exclusive, `44,400` slots, `41,264` resolved, `127` NOAA ARs, `147,556` region rows, `463,530` `whole_spot` continuum detections, `2,284,856` feature rows, `551 MiB` Zstd Parquet; generated with `ssc 0.4.1–0.4.6`; Zenodo DOI [`10.5281/zenodo.25895431`](https://doi.org/10.5281/zenodo.25895431), record page [`zenodo.org/records/25895431`](https://zenodo.org/records/25895431)). |
| `catalog-v1.0` | *In production* | Initial 16.6-year, 12-minute SDO/HMI release (May 2010 – November 2026; exclusive end `2026-12-01`). |

---

[Catalogue overview](index.md) · [← 3. Reading and querying](reading.md) · [Open the Static explorer →](../explorer/)
