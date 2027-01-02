# 2. Formats and downloads

> **Under development:** Catalogue preview releases are hosted exclusively on **Zenodo** (GitHub Releases hosts `ssc` Python package releases only). The canonical `catalog-v1.0` DOI will link from the concept DOI below once production finishes.

## Parquet-only canonical distribution

The published catalogue is stored and distributed in **Apache Parquet (`zstd` compression) only**.

- **Why not full CSV or Excel files?** At 12-minute cadence across 16.6 years, the full feature-level table contains tens of millions of rows, far beyond Excel's row limit (`1,048,576` rows) and many times larger uncompressed as CSV. Keeping one compact, typed Parquet archive avoids duplicating multi-gigabyte text files and preserves exact UTC timestamps, integer IDs, and floating-point precision.
- **Need an Excel-ready CSV for a subset?** Two easy options:
  1. **Browser (small subsets):** Open the [Static explorer](../explorer/), filter by date, NOAA active region, HARP, or minimum area, and click **Export CSV**.
  2. **Local (any filtered slice):** Run a short DuckDB or Python query (see [3. Reading and querying](reading.md)) and save just the matching rows to `.csv`.

## Where to download (Zenodo only)

The Sheffield Solar Catalog is published **solely on Zenodo** as a single canonical, citable archive. There is no duplicate copy on GitHub Releases or inside this git repository:

- **Version DOI (`catalog-v0.2`):** [`10.5281/zenodo.25895431`](https://doi.org/10.5281/zenodo.25895431)
- **Record page:** [https://zenodo.org/records/25895431](https://zenodo.org/records/25895431)
- **Concept DOI (always resolves to latest catalogue version):** [`10.5281/zenodo.25895430`](https://doi.org/10.5281/zenodo.25895430)

GitHub (`gyengen/SheffieldSolarCatalog`) hosts the `ssc` Python library (`vX.Y.Z` releases), documentation website, and Static Explorer frontend only.

### Available preview (`catalog-v0.2`)

Continuous 370-day 12-minute preview (`2010-05-01 → 2011-05-06 UTC` exclusive, `551 MiB` / `576.9 MB` across 5 files, Schema `2.5`, `ssc 0.4.1–0.4.6`):

| File | Rows | Size | Direct Zenodo download | SHA-256 (from `manifest.json`) |
| --- | ---: | ---: | --- | --- |
| `manifest.json` | - | `1.7 kB` | [Download](https://zenodo.org/api/records/25895431/files/manifest.json/content) | Recorded in Zenodo metadata |
| `coverage.parquet` | `44,400` | `295,002 B` | [Download](https://zenodo.org/api/records/25895431/files/coverage.parquet/content) | `3c0c145ffe2461027ee0196ef649cd496908cd0b9abec1bbeb3e333a317c0eef` |
| `regions.parquet` | `147,556` | `4,719,905 B` | [Download](https://zenodo.org/api/records/25895431/files/regions.parquet/content) | `63b36700dc8db047b308fafa5f9bb9aefb4af14fc1e169d9034df1660229a930` |
| `regions_enriched.parquet` | `147,556` | `17,426,922 B` | [Download](https://zenodo.org/api/records/25895431/files/regions_enriched.parquet/content) | `e92f396979adafbffef81f66cdbf25620352a58c964806a90ff72e73553b6923` |
| `ssc_spots_0000.parquet` | `2,284,856` | `554,448,028 B` | [Download](https://zenodo.org/api/records/25895431/files/ssc_spots_0000.parquet/content) | `4ef1a65bc1c97c876f6f4ea09d0e985534b7b1f53756015f17a2103b67ea44c4` |

```bash
# Download all catalog-v0.2 files directly from Zenodo
mkdir -p ./ssc_catalog_v0.2
for f in manifest.json coverage.parquet regions.parquet regions_enriched.parquet ssc_spots_0000.parquet; do
  curl -fL "https://zenodo.org/api/records/25895431/files/${f}/content" -o "./ssc_catalog_v0.2/${f}"
done
```

*(Note on browser access: verified on 2 January 2027 that Zenodo's `/api/records/<ID>/files/<FILE>/content` endpoint serves both `Access-Control-Allow-Origin: *` and `HTTP/1.1 206 Partial Content` byte-`Range` responses (with `OPTIONS` preflight approval for `Range`), enabling the [Static explorer](../explorer/) to query `catalog-v0.2` directly from Zenodo via DuckDB-Wasm with no duplicate copy stored in git. Zenodo applies a `133 req/min` per-IP API rate limit and may return transient nginx `429 Too Many Requests` responses under tight bursts to the same URL. The earlier single-chunk `catalog-v0.1` GitHub Release and staged Explorer copies have been removed.)*

### Full archive *(once `catalog-v1.0` is published)*

The full 16.6-year release will be published directly on **Zenodo** as a new version under concept DOI [`10.5281/zenodo.25895430`](https://doi.org/10.5281/zenodo.25895430).

## Verify your download

Check every downloaded file against the SHA-256 digests recorded in `manifest.json`. From a local clone of this repository (with `pyarrow` installed via `pip install pyarrow`), run the automated validator described in [4. Versioning and release checks](versioning.md):

```bash
python3 explorer/scripts/verify_catalogue.py \
  --dir ./ssc_catalog_v0.2 \
  --expected-version catalog-v0.2 \
  --cadence-min 12
```

*(Add `--strict-release` for finalised `catalog-v1.0` releases with a published Zenodo DOI inside `manifest.json`. Without cloning the repository, you can check individual file checksums directly against `manifest.json` using `sha256sum` on Linux or `shasum -a 256` on macOS.)*

---

[Catalogue overview](index.md) · [← 1. Contents and shard layout](contents.md) · [Next: 3. Reading and querying →](reading.md)
