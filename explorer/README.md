# SSC Static Explorer + Helioviewer v2 Overlay

Zero-backend static web app for browsing [Sheffield Solar Catalog](https://gyengen.github.io/SheffieldSolarCatalog/) Schema 2.5 Parquet tables in the browser with **DuckDB-Wasm `1.32.0`** over HTTP `Range` requests, overlaid on live SDO/HMI imagery from Helioviewer v2.

## Contents

- `index.html`, `assets/styles.css`, `assets/app.js`, `assets/mark.svg`: standalone static app (no build step, portable to `build/website/site/explorer/` or its own repo).
- **Default dataset (hosted on Zenodo only, no copy stored in git or GitHub Releases):** [`catalog-v0.2`](https://doi.org/10.5281/zenodo.25895431) ([Zenodo record `25895431`](https://zenodo.org/records/25895431), concept DOI [`10.5281/zenodo.25895430`](https://doi.org/10.5281/zenodo.25895430), `2010-05-01 → 2011-05-06 UTC` exclusive, `44,400` 12-minute slots, `2,284,856` feature rows, `551 MiB` Zstd Parquet, `ssc 0.4.1–0.4.6`, Schema `2.5`), loaded via `https://zenodo.org/api/records/25895431/files/manifest.json/content`. The previous `catalog-v0.1` GitHub Release and both staged `explorer/data/` preview bundles have been removed.
- `scripts/enrich_regions.py`: reusable post-run enricher producing `regions_enriched.parquet` and `manifest.json` from SSC `catalog.parquet` / sharded `ssc_spots_XXXX.parquet`, optional `regions.parquet` (preserving quiet patches with `spots == 0` and `NULL` geometry), and optional `coverage.parquet`. Since `ssc >= 0.4.3`, the pipeline also writes `regions_enriched.parquet` natively alongside `regions.parquet`.
- `scripts/merge_chunks.py`: merges completed chunk directories chronologically into Zstd Parquet shards with exact Schema 2.5 casting, timestamp-boundary shard rotation, optional JSOC `missing_harp` auditing, `manifest.json`, and automatic `verify_catalogue.py` verification.
- `scripts/verify_catalogue.py`: validates release shards, exact 69/28/11 schemas, cross-table invariants, file-order coverage continuity, and optional strict release checks.
- `scripts/serve_range.py`: tiny local static server implementing HTTP `206 Partial Content` byte-range requests for DuckDB-Wasm testing.
- `scripts/build_demo_parquet.py`: optional utility to build a small local sample Parquet bundle from `website/assets/morphology-spots-stride4.csv` for offline development.

Explorer features include paginated multi-slot browsing (`All matching dates`), explicit filter `Apply`, quiet active-region inspection, derived `mag_mean_g` on joined magnetogram rows, canonical 28-column Parquet export, full-result CSV export, `SQL / Python` snippets (including `Spot shard SQL` and real PyArrow `filters`), and a schematic full-disc fallback prior to `2010-12-06 06:53 UTC`.

## Local Preview (with HTTP Range support)

Python's built-in `http.server` does **not** implement `206 Partial Content` byte-range requests. Use a Range-capable static server (for example `npx serve` or the included Range server) when loading local Parquet bundles via `?manifest=./...`; the default Zenodo dataset already serves `206` remotely:

```bash
python3 explorer/scripts/serve_range.py --port 8765 --dir explorer
# Then open http://localhost:8765/
```

## Pointing at a Preview Release or Full 16.6-Year Archive

1. Build `regions_enriched.parquet` and `manifest.json` from your SSC Parquet outputs (for multi-chunk Slurm arrays, use `explorer/scripts/merge_chunks.py` first):

   ```bash
   python3 explorer/scripts/enrich_regions.py \
     --catalog /path/to/ssc_spots_*.parquet \
     --regions /path/to/regions.parquet \
     --coverage /path/to/coverage.parquet \
     --out-dir /path/to/mirror/ \
     --catalogue-version "catalog-v1.0" \
     --data-base-url "./" \
     --zenodo-doi "10.5281/zenodo.XXXXXXX" \
     --dataset-label "SSC 16.6-yr 12-min archive"
   ```

2. Verify mirror CORS + `Range` headers before publishing:

   ```bash
   curl -sI -H "Range: bytes=0-1023" -H "Origin: https://gyengen.github.io" <parquet_url>
   ```

   Expect `206 Partial Content` and `Access-Control-Allow-Origin`.

3. Open the explorer with `?manifest=<https://zenodo.org/api/records/<ID>/files/manifest.json/content>` (or update `DEFAULT_MANIFEST_URL` in `assets/app.js`). `app.js` automatically maps relative `./` file entries in a Zenodo manifest to `https://zenodo.org/api/records/<ID>/files/<filename>/content`.

## Verified Zenodo, Helioviewer v2 API & DuckDB-Wasm Notes

- **Zenodo `/api/records/<ID>/files/<FILE>/content` CORS + HTTP `Range` (verified 2027-01-02):** Unlike `/records/<ID>/files/<FILE>` (no CORS headers), the `/api/records/<ID>/files/<FILE>/content` endpoint returns `Access-Control-Allow-Origin: *`, `Accept-Ranges: bytes`, `OPTIONS` preflight approval for `Range`, and `HTTP/1.1 206 Partial Content` on byte-range requests. Live browser DuckDB-Wasm `1.32.0` queries passed against `catalog-v0.2` (`266 ms` filtered `Range` query on the `554.4 MB` `ssc_spots_0000.parquet` with `directIO=true`). Zenodo's API rate limit is `133 req/min` per IP (`X-RateLimit-Limit: 133`), and nginx can also return transient `429 Too Many Requests` under tight bursts to the same URL; avoid unnecessary full-table scans on large shards.
- `takeScreenshot/` (`sourceId=18` HMI continuum, `sourceId=19` HMI magnetogram) returns exact requested `width × height` PNGs (verified `900×900` full disc and `600×600` zoomed RGBA) with `watermark=true`. No CORS headers are needed because it loads via `<img>`.
- **Undocumented `y0` sign convention:** `takeScreenshot/` treats `y0` as **positive-SOUTH (image-down)**, opposite of helioprojective `+y_arcsec` North-up (empirically verified on `NOAA 13615`, `2024-03-24 11:58:59 UTC`, `y = -95.0″` centred cleanly at `y0=+95` and shifted off-centre at `y0=-95`). `app.js` negates `y0` solely on the outgoing API query string while keeping internal state and UI readouts in standard helioprojective coordinates.
- `getClosestImage/` returned **no `Access-Control-Allow-Origin` header** (checked via `GET` and `HEAD` with `Origin: https://gyengen.github.io` on 2026-12-27), so direct browser `fetch()` is blocked by CORS. `manifest.json` defaults `"helioviewer_check_closest_image": false` to avoid noisy console errors.
- **Helioviewer v2 HMI archive start (`2010-12-06 06:53:41 UTC`):** verified via `getClosestImage/` on 2026-12-29 that both `sourceId=18` (HMI Int, id `111317874`) and `sourceId=19` (HMI Mag, id `111319006`) begin on `2010-12-06 06:53:41 UTC`, nearly 7 months after JSOC `hmi.ic_45s`/`hmi.m_45s` began in May 2010. Requests for earlier slots silently return the December 2010 frame if unguarded, so `app.js` suppresses Helioviewer image requests prior to `2010-12-06T06:53:41Z` (rendering a schematic disc instead) and shows live HMI imagery from `2010-12-06` onward (including the `catalog-v0.2` default landing slot).
- **DuckDB-Wasm (`1.32.0`):** `strftime()` rejects `TIMESTAMPTZ` without the ICU extension loaded, so display queries cast `CAST(time AS TIMESTAMP)` and `WHERE` filters use sargable half-open `TIMESTAMPTZ` ranges (enabling Parquet row-group min/max pruning).

## Scientific & Visual Caveats

- Helioviewer images are 8-bit compressed display products for context only: never measure science quantities from them.
- All magnetic quantities (flux, imbalance, mean radial field) are **experimental**.
- Dashed overlay boxes represent **region spread** (`x/y_arcsec_min..max`, spot-centroid bounds), *not* outer penumbral pixel contours.
- When `unsplit_spots > 0`, umbral absence is not physically proven.
- Missing or failed `coverage.parquet` slots are never displayed as zero measurements.
