# 3. Reading and querying

> **Under development:** Examples below run directly against the live [`catalog-v0.1`](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/catalog-v0.1) preview (`ssc_catalog_v0.1/`, NOAA `11072`, `2010-05-20`) and use the same `Schema 2.5` Parquet layout planned for `catalog-v1.0`. Swap the folder path, region, and dates once `catalog-v1.0` is released.

Before running statistics, keep two essential rules in mind (see [Data dictionary](../DATA_DICTIONARY.md)):

1. **Avoid double-counting:** Each spot can have up to three masks (`whole_spot`, `umbra`, `penumbra_only`) across two channels (`continuum`, `magnetogram`). For spot counts and areas, filter to **`feature = 'whole_spot' AND obs_type = 'continuum'`**. Pair magnetogram measurements using **`feature_id`**.
2. **Never treat gaps as zero:** Always check `coverage.parquet` for `missing_*`, `rejected_quality`, or `failed` slots (for example, see [4. Early-mission HMI HARP header rotation mismatch](../issues/mharp-header-rotation.md)).

## DuckDB *(recommended for large archives)*

DuckDB queries multiple Parquet shards directly from disk without loading the full archive into RAM and exports filtered subsets straight to Excel-ready CSV:

```python
import duckdb

# Query one NOAA active region across all shards
df = duckdb.sql("""
    SELECT time, noaa, harpnum, spot_id, area_msh, lat_deg, lon_deg, quality_flags
    FROM 'ssc_catalog_v0.1/ssc_spots_*.parquet'
    WHERE noaa = 11072
      AND feature = 'whole_spot'
      AND obs_type = 'continuum'
    ORDER BY time, spot_id
""").df()

# Save a small filtered slice to Excel-ready CSV
duckdb.sql("""
    COPY (
        SELECT time, noaa, harpnum, spot_id, area_msh, lat_deg, lon_deg, quality_flags
        FROM 'ssc_catalog_v0.1/ssc_spots_*.parquet'
        WHERE time >= TIMESTAMPTZ '2010-05-20 00:00:00+00'
          AND time <  TIMESTAMPTZ '2010-05-21 00:00:00+00'
          AND feature = 'whole_spot'
          AND obs_type = 'continuum'
        ORDER BY time, noaa, spot_id
    ) TO 'ssc_2010-05-20_spots.csv' (HEADER, DELIMITER ',')
""")
```

## PyArrow and pandas

```python
from glob import glob
import pyarrow.dataset as ds

shards = sorted(glob("ssc_catalog_v0.1/ssc_spots_*.parquet"))
dataset = ds.dataset(shards, format="parquet")
table = dataset.to_table(
    columns=["time", "noaa", "harpnum", "area_msh", "lat_deg", "lon_deg"],
    filter=(
        (ds.field("noaa") == 11072)
        & (ds.field("feature") == "whole_spot")
        & (ds.field("obs_type") == "continuum")
    ),
)
df = table.to_pandas()
```

*(To read only the compact group summaries without touching spot shards, load `regions_enriched.parquet` or `regions.parquet` directly with `pandas.read_parquet()`.)*

## Polars *(lazy scan)*

```python
import polars as pl

df = (
    pl.scan_parquet("ssc_catalog_v0.1/ssc_spots_*.parquet")
    .filter(
        (pl.col("noaa") == 11072)
        & (pl.col("feature") == "whole_spot")
        & (pl.col("obs_type") == "continuum")
    )
    .select(["time", "noaa", "harpnum", "spot_id", "area_msh", "lat_deg", "lon_deg"])
    .sort(["time", "spot_id"])
    .collect()
)
```

## Check observation coverage

```python
import pandas as pd

cov = pd.read_parquet("ssc_catalog_v0.1/coverage.parquet")
print(cov["status"].value_counts())
```

---

[Catalogue overview](index.md) · [← 2. Formats and downloads](download.md) · [Next: 4. Versioning and release checks →](versioning.md)
