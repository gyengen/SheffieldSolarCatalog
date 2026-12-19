# Catalogue structure and formats

A saved SSC catalogue organises solar measurements, segmentation masks, and provenance into structured tables and export formats. Use the [Data dictionary](DATA_DICTIONARY.md) for exact field definitions, units, and quality flags.

## 1. Table levels

| Table / view | What one row represents | Python access |
| --- | --- | --- |
| **Coverage** | One requested UTC time slot (`detections`, `no_spots`, `no_numbered_harp`, `missing_*`, `rejected_quality`, `failed`, or `pending`). | `catalog.coverage()` |
| **Regions** | Active-region totals per exposure, NOAA number, and HARP patch. | `catalog.regions()` |
| **Whole spots / Umbrae** | One detected feature per exposure (joining continuum geometry and magnetic flux). | `catalog.spots()`, `catalog.umbrae()` |
| **Image rows** | One feature in one image channel (`continuum` or `magnetogram`) and mask (`whole_spot`, `umbra`, or `penumbra_only`). | `catalog.measure()` |
| **Optional model tables** | Experimental photospheric structure and potential-field height profiles (`magnetic_structure`, `potential_field`, `decay_index`). | `catalog.atmospheric_table(...)` |

> **Counting features:** Always count whole spots or umbrae from `spots()` / `umbrae()` (or the `features` view in SQLite) rather than `catalog.measure()`, which includes separate rows for each image channel and mask.

## 2. Export formats

SSC writes any combination of the following formats (selected via `formats` in [Parameters reference](PARAMETERS.md)):

- **`csv`** — writes `catalog.csv` (feature rows) and optionally `regions.csv` (active-region summaries). Distribute `catalog_metadata.json` alongside CSV files to retain field definitions and provenance.
- **`sqlite`** — writes `catalog.sqlite` containing the `spots`, `regions`, `coverage`, and `metadata` tables plus a continuum-only `features` view.
- **`parquet`** — writes compressed `catalog.parquet` and `regions.parquet` tables with UTC timestamps (requires the optional `pyarrow` dependency: `pip install ".[parquet]"`).
- **`fits`** — writes per-region prepared continuum and magnetogram FITS cutouts alongside `WHOLE_SPOT`, `UMBRA`, `PENUMBRA_ONLY`, `LAT`, and `LON` extensions, preserving WCS and ROI headers.
- **`png` / `pdf`** — renders annotated region cutouts with whole-spot and umbral contours (and optional full-disc overviews when `full_disk=True`).
- **`html`** — creates a self-contained `report.html` summary with coverage, plots, and sample tables (up to 500 regional records, 200 image rows, 100 flagged/missing slots, and 20 illustrated records).

## 3. Directory layout and provenance files

A streamed run directory (such as `research-july/`) contains both public exports and internal state:

```text
research-july/
├── catalog.csv                 # Feature measurement table (when csv selected)
├── regions.csv                 # Regional summary table (when include_regions=True)
├── catalog.sqlite              # Queryable SQLite export (when sqlite selected)
├── report.html                 # Standalone HTML summary (when html selected)
├── catalog_metadata.json       # Full manifest: definitions, coverage, SHA-256 digests
├── run_config.json             # Portable recipe for ssc.load_config() / ssc replay
├── METHODS.md                  # Auto-generated plain-text methods summary
├── CITATION.bib                # BibTeX entries for SSC and segmentation methods
├── products/                   # Immutable per-attempt image/FITS outputs
└── .ssc/
    └── index.sqlite            # Internal streaming index used by ssc.open_catalog() and resume
```

Keep the hidden `.ssc/` directory and raw FITS inputs (`data_dir`) with the run if you plan to reopen, resume, re-export, or verify the catalogue later.
