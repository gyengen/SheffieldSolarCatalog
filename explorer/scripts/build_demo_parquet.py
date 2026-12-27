#!/usr/bin/env python3
"""Generate the real-data demo Parquet bundle for the SSC Explorer prototype.

Converts website/assets/morphology-spots-stride4.csv (real SSC Schema 2.5 whole_spot
continuum output from Case Study 9, 42 UTC slots spanning 2010-2025) into:
  - explorer/data/regions_enriched.parquet
  - explorer/data/ssc_spots_0000.parquet
  - explorer/data/coverage.parquet
  - explorer/data/manifest.json

All values come directly from the published Case Study 9 CSV; no scientific values
are invented. Magnetogram rows are absent in that CSV, so mean_field_g is NULL.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from enrich_regions import (  # noqa: E402
    aggregate_region_rows,
    parquet_file_entry,
    write_regions_enriched,
)

CSV_PATH = REPO_ROOT / "website" / "assets" / "morphology-spots-stride4.csv"
MODELS_JSON = REPO_ROOT / "ssc" / "models.json"
OUT_DIR = REPO_ROOT / "explorer" / "data"

TEXT_COLS = {
    "spot_key",
    "feature_id",
    "quantity",
    "unit",
    "obs_type",
    "feature",
    "quality_flags",
    "area_method",
}
INT_COLS = {
    "harpnum",
    "noaa",
    "spot_id",
    "parent_spot_id",
    "n_pixels",
    "n_valid",
    "umbra_count",
    "touches_boundary",
    "has_umbra",
}
DROP_COLS = {"slot_idx", "slot_id", "slot_date"}

COVERAGE_SCHEMA = pa.schema(
    [
        ("slot", pa.timestamp("us", tz="UTC")),
        ("actual", pa.timestamp("us", tz="UTC")),
        ("status", pa.string()),
        ("reason", pa.string()),
        ("flags", pa.string()),
        ("regions", pa.int64()),
        ("spots", pa.int64()),
    ]
)


def parse_utc(raw: str) -> datetime:
    dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def convert_value(col: str, raw: str):
    if raw is None or raw == "":
        return None
    if col == "time":
        return parse_utc(raw)
    if col in TEXT_COLS:
        return raw
    if col in INT_COLS:
        return int(float(raw))
    return float(raw)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        csv_fields = [c for c in (reader.fieldnames or []) if c not in DROP_COLS]
        raw_rows = list(reader)

    spot_fields = list(csv_fields)
    if "obs_type" not in spot_fields:
        idx = spot_fields.index("feature") + 1
        spot_fields.insert(idx, "obs_type")

    spot_rows = []
    for raw in raw_rows:
        rec = {}
        for col in spot_fields:
            if col == "obs_type":
                rec[col] = "continuum" if raw.get("quantity") == "corrected_continuum" else "magnetogram"
            else:
                rec[col] = convert_value(col, raw.get(col, ""))
        spot_rows.append(rec)

    # Sort strictly by (time, feature_id, obs_type) to match production shard contract.
    spot_rows.sort(key=lambda r: (r["time"], r["feature_id"] or "", r["obs_type"] or ""))

    def field_type(col: str) -> pa.DataType:
        if col == "time":
            return pa.timestamp("us", tz="UTC")
        if col in TEXT_COLS:
            return pa.string()
        if col in INT_COLS:
            return pa.int64()
        return pa.float64()

    spot_schema = pa.schema([(c, field_type(c)) for c in spot_fields])
    spots_path = OUT_DIR / "ssc_spots_0000.parquet"
    # Small row groups (~250 rows -> 5 groups) to exercise row-group pruning on the demo file.
    pq.write_table(
        pa.Table.from_pylist(spot_rows, schema=spot_schema),
        spots_path,
        compression="zstd",
        row_group_size=250,
        write_statistics=True,
    )

    # Build regions_enriched.parquet (filtering explicitly per contract).
    continuum_whole = [
        r for r in spot_rows if r.get("feature") == "whole_spot" and r.get("obs_type") == "continuum"
    ]
    enriched_rows = aggregate_region_rows(continuum_whole)
    enriched_path = OUT_DIR / "regions_enriched.parquet"
    write_regions_enriched(enriched_path, enriched_rows, row_group_size=100)

    # Build coverage.parquet strictly from the 42 real Case Study 9 timestamps.
    by_time: dict[datetime, list[dict]] = {}
    for r in enriched_rows:
        by_time.setdefault(r["time"], []).append(r)

    cov_rows = []
    for t in sorted(by_time):
        rs = by_time[t]
        cov_rows.append(
            {
                "slot": t,
                "actual": t,
                "status": "detections",
                "reason": None,
                "flags": "[]",
                "regions": len(rs),
                "spots": sum(int(r["spots"]) for r in rs),
            }
        )
    cov_path = OUT_DIR / "coverage.parquet"
    pq.write_table(
        pa.Table.from_pylist(cov_rows, schema=COVERAGE_SCHEMA),
        cov_path,
        compression="zstd",
        row_group_size=100,
        write_statistics=True,
    )

    models_meta = json.loads(MODELS_JSON.read_text(encoding="utf-8"))
    unet_sha256 = models_meta["models"]["unet"]["sha256"]

    manifest = {
        "schema_version": "2.5",
        "ssc_version": "0.4.1",
        "model_sha256": unet_sha256,
        "zenodo_doi": "PENDING_FULL_RUN_DOI",
        "data_base_url": "./",
        "helioviewer_check_closest_image": False,
        "is_demo": True,
        "dataset_label": "Case Study 9 sample (42 daily slots, 2010–2025, whole_spot continuum only)",
        "source_file": "website/assets/morphology-spots-stride4.csv",
        "pilot_note": "The 2023-07-01 00:00–04:48 UTC 24-slot pilot is not checked into this repository. Replace explorer/data/ and manifest.json using explorer/scripts/enrich_regions.py once the pilot or full 16.6-year Parquet bundle is hosted.",
        "duckdb_wasm_version": "1.32.0",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": [
            parquet_file_entry(enriched_path, role="regions_enriched", time_col="time"),
            parquet_file_entry(cov_path, role="coverage", time_col="slot"),
            parquet_file_entry(spots_path, role="spots", time_col="time"),
        ],
    }
    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"spots:    {len(spot_rows)} rows -> {spots_path} ({spots_path.stat().st_size:,} B)")
    print(f"regions:  {len(enriched_rows)} rows -> {enriched_path} ({enriched_path.stat().st_size:,} B)")
    print(f"coverage: {len(cov_rows)} rows -> {cov_path} ({cov_path.stat().st_size:,} B)")
    print(f"manifest: {manifest_path}")


if __name__ == "__main__":
    main()
