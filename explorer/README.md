# SSC Static Explorer + Helioviewer v2 Overlay

Zero-backend static web app for browsing [Sheffield Solar Catalog](https://gyengen.github.io/SheffieldSolarCatalog/) Schema 2.5 Parquet tables in the browser with **DuckDB-Wasm `1.32.0`** over HTTP `Range` requests, overlaid on live SDO/HMI imagery from Helioviewer v2.

## Contents

- `index.html`, `assets/styles.css`, `assets/app.js`, `assets/mark.svg`: standalone static app (no build step, portable to `build/website/site/explorer/` or its own repo).
- `data/catalog-v0.1/`: **default** explorer dataset, the first real 12-minute preview chunk (`2010-05-11 → 2010-05-21 UTC`, `1,200` slots, `0.15 MiB`, `ssc 0.4.1`, all coverage states including `detections`, `no_spots`, `no_numbered_harp`, `missing_harp`, `missing_continuum`, and `failed`).
- `data/`: legacy Case Study 9 sample (`website/assets/morphology-spots-stride4.csv`, 42 daily slots spanning 2010-2025, `whole_spot` continuum only, canonical schema order, `ssc 0.4.5` metadata), still accessible at `?manifest=./data/manifest.json`.
- `scripts/enrich_regions.py`: reusable post-run enricher producing `regions_enriched.parquet` and `manifest.json` from SSC `catalog.parquet` / sharded `ssc_spots_XXXX.parquet`, optional `regions.parquet` (preserving quiet patches with `spots == 0` and `NULL` geometry), and optional `coverage.parquet`. Since `ssc >= 0.4.3`, the pipeline also writes `regions_enriched.parquet` natively alongside `regions.parquet`.
- `scripts/merge_chunks.py`: merges completed chunk directories chronologically into Zstd Parquet shards with exact Schema 2.5 casting, timestamp-boundary shard rotation, optional JSOC `missing_harp` auditing, `manifest.json`, and automatic `verify_catalogue.py` verification.
- `scripts/verify_catalogue.py`: validates release shards, exact 69/28/11 schemas, cross-table invariants, file-order coverage continuity, and optional strict release checks.
- `scripts/serve_range.py`: tiny local static server implementing HTTP `206 Partial Content` byte-range requests for DuckDB-Wasm testing.
- `scripts/build_demo_parquet.py`: regenerates `data/` from `website/assets/morphology-spots-stride4.csv`.

Explorer features include paginated multi-slot browsing (`All matching dates`), explicit filter `Apply`, quiet active-region inspection, derived `mag_mean_g` on joined magnetogram rows, canonical 28-column Parquet export, full-result CSV export, `SQL / Python` snippets (including `Spot shard SQL` and real PyArrow `filters`), and a schematic full-disc fallback prior to `2010-12-06 06:53 UTC`.

## Local Preview (with HTTP Range support)

Python's built-in `http.server` does **not** implement `206 Partial Content` byte-range requests. Use a Range-capable static server (for example `npx serve` or the included Range server):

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

   Expect `206 Partial Content`, `Access-Control-Allow-Origin`, and `Access-Control-Expose-Headers` containing `Content-Range` and `Content-Length`.

3. Open the explorer with `?manifest=<https://mirror-host/manifest.json>` (or replace `explorer/data/catalog-v0.1/manifest.json`).

## Verified Helioviewer v2 API & DuckDB-Wasm Notes

- `takeScreenshot/` (`sourceId=18` HMI continuum, `sourceId=19` HMI magnetogram) returns exact requested `width × height` PNGs (verified `900×900` full disc and `600×600` zoomed RGBA) with `watermark=true`. No CORS headers are needed because it loads via `<img>`.
- **Undocumented `y0` sign convention:** `takeScreenshot/` treats `y0` as **positive-SOUTH (image-down)**, opposite of helioprojective `+y_arcsec` North-up (empirically verified on `NOAA 13615`, `2024-03-24 11:58:59 UTC`, `y = -95.0″` centred cleanly at `y0=+95` and shifted off-centre at `y0=-95`). `app.js` negates `y0` solely on the outgoing API query string while keeping internal state and UI readouts in standard helioprojective coordinates.
- `getClosestImage/` returned **no `Access-Control-Allow-Origin` header** (checked via `GET` and `HEAD` with `Origin: https://gyengen.github.io` on 2026-12-27), so direct browser `fetch()` is blocked by CORS. `manifest.json` defaults `"helioviewer_check_closest_image": false` to avoid noisy console errors.
- **Helioviewer v2 HMI archive start (`2010-12-06 06:53:41 UTC`):** verified via `getClosestImage/` on 2026-12-29 that both `sourceId=18` (HMI Int, id `111317874`) and `sourceId=19` (HMI Mag, id `111319006`) begin on `2010-12-06 06:53:41 UTC`, nearly 7 months after JSOC `hmi.ic_45s`/`hmi.m_45s` began in May 2010. Requests for earlier slots (including all of `catalog-v0.1`) silently return the December 2010 frame if unguarded, so `app.js` suppresses Helioviewer image requests prior to `2010-12-06T06:53:41Z` rather than displaying mismatched imagery.
- **DuckDB-Wasm (`1.32.0`):** `strftime()` rejects `TIMESTAMPTZ` without the ICU extension loaded, so display queries cast `CAST(time AS TIMESTAMP)` and `WHERE` filters use sargable half-open `TIMESTAMPTZ` ranges (enabling Parquet row-group min/max pruning).

## Scientific & Visual Caveats

- Helioviewer images are 8-bit compressed display products for context only: never measure science quantities from them.
- All magnetic quantities (flux, imbalance, mean radial field) are **experimental**.
- Dashed overlay boxes represent **region spread** (`x/y_arcsec_min..max`, spot-centroid bounds), *not* outer penumbral pixel contours.
- When `unsplit_spots > 0`, umbral absence is not physically proven.
- Missing or failed `coverage.parquet` slots are never displayed as zero measurements.
