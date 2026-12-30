# 2. Formats and downloads

> **Under development:** Download URLs, release tags, and the canonical Zenodo DOI will be published here once `catalog-v1.0` completes verification.

## Parquet-only canonical distribution

The published catalogue is stored and distributed in **Apache Parquet (`zstd` compression) only**.

- **Why not full CSV or Excel files?** At 12-minute cadence across 16.6 years, the full feature-level table contains tens of millions of rows—far beyond Excel's row limit (`1,048,576` rows) and many times larger uncompressed as CSV. Keeping one compact, typed Parquet archive avoids duplicating multi-gigabyte text files and preserves exact UTC timestamps, integer IDs, and floating-point precision.
- **Need an Excel-ready CSV for a subset?** Two easy options:
  1. **Browser (small subsets):** Open the [Static explorer](../explorer/), filter by date, NOAA active region, HARP, or minimum area, and click **Export CSV**.
  2. **Local (any filtered slice):** Run a short DuckDB or Python query (see [3. Reading and querying](reading.md)) and save just the matching rows to `.csv`.

## Where to download

Once released, the exact same verified shards and `manifest.json` will be published in two places:

1. **Zenodo *(canonical archival DOI)*** — permanent, citable record for publications (cite the version DOI for reproducibility or the concept DOI for the latest release).
2. **GitHub Releases *(convenient mirror)*** — attached to a dedicated **`catalog-vX.Y`** release tag inside this repository (kept separate from `vX.Y.Z` software releases).

### Available preview (`catalog-v0.1`)

Download directly from [`catalog-v0.1` on GitHub Releases](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/catalog-v0.1) (includes `ssc_spots_0000.parquet`, `regions.parquet`, `regions_enriched.parquet`, `coverage.parquet`, and `manifest.json`), or via the `gh` CLI:

```bash
# Download the first real 12-min preview chunk (2010-05-11 -> 2010-05-21 UTC, 0.15 MiB)
gh release download catalog-v0.1 \
  --repo gyengen/SheffieldSolarCatalog \
  --dir ./ssc_catalog_v0.1
```

*(Note on browser access: verified on 29 December 2026 that GitHub Releases serves `HTTP/2 206` byte-`Range` responses for Python/DuckDB/curl, **without** `Access-Control-Allow-Origin` headers. The [Static explorer](../explorer/) therefore loads the staged copy under `explorer/data/catalog-v0.1/` by default instead of fetching GitHub Releases directly.)*

### Full archive command *(once `catalog-v1.0` is published)*

```bash
gh release download catalog-v1.0 \
  --repo gyengen/SheffieldSolarCatalog \
  --dir ./ssc_catalog_v1.0
```

## Verify your download

Check every downloaded file against the SHA-256 digests recorded in `manifest.json`. From a local clone of this repository (with `pyarrow` installed via `pip install pyarrow`), run the automated validator described in [4. Versioning and release checks](versioning.md):

```bash
python3 explorer/scripts/verify_catalogue.py \
  --dir ./ssc_catalog_v0.1 \
  --expected-version catalog-v0.1 \
  --cadence-min 12
```

*(Add `--strict-release` for finalised `catalog-v1.0` releases with a published Zenodo DOI. Without cloning the repository, you can check individual file checksums directly against `manifest.json` using `sha256sum` on Linux or `shasum -a 256` on macOS.)*

---

[Catalogue overview](index.md) · [← 1. Contents and shard layout](contents.md) · [Next: 3. Reading and querying →](reading.md)
