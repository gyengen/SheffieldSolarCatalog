# 2. Formats and downloads

> **Under development:** Download URLs, release tags, and the canonical Zenodo DOI will be published here once `catalog-v1.0` completes verification.

## Parquet-only canonical distribution

The published catalogue is stored and distributed in **Apache Parquet (`zstd` compression) only**.

- **Why not full CSV or Excel files?** At 12-minute cadence across 16.6 years, the full feature-level table contains tens of millions of rows, far beyond Excel's row limit (`1,048,576` rows) and many times larger uncompressed as CSV. Keeping one compact, typed Parquet archive avoids duplicating multi-gigabyte text files and preserves exact UTC timestamps, integer IDs, and floating-point precision.
- **Need an Excel-ready CSV for a subset?** Two easy options:
  1. **Browser (small subsets):** Open the [Static explorer](../explorer/), filter by date, NOAA active region, HARP, or minimum area, and click **Export CSV**.
  2. **Local (any filtered slice):** Run a short DuckDB or Python query (see [3. Reading and querying](reading.md)) and save just the matching rows to `.csv`.

## Where to download

Once released, the exact same verified shards and `manifest.json` will be published in two places:

1. **Zenodo *(canonical archival DOI)***: permanent, citable record for publications (cite the version DOI for reproducibility or the concept DOI for the latest release).
2. **GitHub Releases *(convenient mirror)***: attached to a dedicated **`catalog-vX.Y`** release tag inside this repository (kept separate from `vX.Y.Z` software releases).

### Available preview (`catalog-v0.2`)

Download the canonical 370-day preview (`2010-05-01 → 2011-05-06 UTC` exclusive, `551 MiB` / `576.9 MB` across 5 files) directly from **Zenodo**:

- Version DOI: [`10.5281/zenodo.25895431`](https://doi.org/10.5281/zenodo.25895431) (`https://zenodo.org/records/25895431`)
- Concept DOI (always resolves to latest version): [`10.5281/zenodo.25895430`](https://doi.org/10.5281/zenodo.25895430)

Included files: `ssc_spots_0000.parquet` (`554.4 MB`), `regions_enriched.parquet` (`17.4 MB`), `regions.parquet` (`4.7 MB`), `coverage.parquet` (`295.0 kB`), and `manifest.json` (`1.7 kB`).

```bash
# Download catalog-v0.2 files directly via Zenodo's content API
mkdir -p ./ssc_catalog_v0.2
for f in manifest.json coverage.parquet regions.parquet regions_enriched.parquet ssc_spots_0000.parquet; do
  curl -fL "https://zenodo.org/api/records/25895431/files/${f}/content" -o "./ssc_catalog_v0.2/${f}"
done
```

*(Note on browser access: verified on 2 January 2027 that Zenodo's `/api/records/<ID>/files/<FILE>/content` endpoint serves both `Access-Control-Allow-Origin: *` and `HTTP/1.1 206 Partial Content` byte-`Range` responses (with `OPTIONS` preflight approval for `Range`), enabling the [Static explorer](../explorer/) to query `catalog-v0.2` directly from Zenodo via DuckDB-Wasm with no duplicate copy stored in git. Zenodo applies a `133 req/min` per-IP API rate limit and may return transient nginx `429 Too Many Requests` responses under tight bursts to the same URL. The earlier single-chunk preview [`catalog-v0.1`](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/catalog-v0.1) remains archived on GitHub Releases but has been withdrawn from the Explorer.)*

### Full archive *(once `catalog-v1.0` is published)*

The full 16.6-year release will be published on Zenodo under its canonical DOI (and linked from the concept DOI above). GitHub Releases is not used to host full-archive copies once file counts and total size exceed practical repository limits.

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
