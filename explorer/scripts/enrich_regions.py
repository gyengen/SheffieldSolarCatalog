#!/usr/bin/env python3
"""Build enriched group-level regions_enriched.parquet and manifest.json from SSC Parquet outputs.

Implements the Schema 2.5 data contract described in docs/DATA_DICTIONARY.md:
- Never double-counts masks or channels: filters feature == 'whole_spot' AND obs_type == 'continuum'.
- Optionally joins obs_type == 'magnetogram' rows on feature_id for area-weighted mean_field_g.
- Propagates unavailable contributions as NULL (never fabricates 0).
- Preserves quiet-patch rows (spots == 0) from regions.parquet with NULL geometry/ratios/extrema.
- Computes circular area-weighted mean Carrington longitude (lon_deg).
- Computes spot-centroid spread box (x/y_arcsec_min/max), NOT outer penumbral pixel bounds.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

REGIONS_ENRICHED_SCHEMA = pa.schema(
    [
        ("time", pa.timestamp("us", tz="UTC")),
        ("noaa", pa.int64()),
        ("harpnum", pa.int64()),
        ("spots", pa.int64()),
        ("umbrae", pa.int64()),
        ("unsplit_spots", pa.int64()),
        ("area_msh", pa.float64()),
        ("area_km2", pa.float64()),
        ("largest_spot_fraction", pa.float64()),
        ("positive_flux_mx", pa.float64()),
        ("negative_flux_mx", pa.float64()),
        ("signed_flux_mx", pa.float64()),
        ("unsigned_flux_mx", pa.float64()),
        ("flux_imbalance", pa.float64()),
        ("x_arcsec", pa.float64()),
        ("y_arcsec", pa.float64()),
        ("r_arcsec", pa.float64()),
        ("lat_deg", pa.float64()),
        ("lcm_deg", pa.float64()),
        ("lon_deg", pa.float64()),
        ("mu_aw", pa.float64()),
        ("x_arcsec_min", pa.float64()),
        ("x_arcsec_max", pa.float64()),
        ("y_arcsec_min", pa.float64()),
        ("y_arcsec_max", pa.float64()),
        ("contrast_aw", pa.float64()),
        ("mean_field_g", pa.float64()),
        ("quality_flags", pa.string()),
    ]
)


def _is_finite(val: Any) -> bool:
    return val is not None and isinstance(val, (int, float)) and math.isfinite(val)


def _weighted_mean(pairs: list[tuple[float, float]]) -> float | None:
    """Compute weighted mean if all values and weights are valid with positive total weight."""
    if not pairs:
        return None
    wsum = sum(w for _, w in pairs)
    if wsum <= 0.0 or not math.isfinite(wsum):
        return None
    return sum(v * w for v, w in pairs) / wsum


def _circular_weighted_mean_deg(pairs: list[tuple[float, float]]) -> float | None:
    """Area-weighted circular mean for Carrington longitude in [0, 360)."""
    if not pairs:
        return None
    wsum = sum(w for _, w in pairs)
    if wsum <= 0.0:
        return None
    s = sum(w * math.sin(math.radians(deg)) for deg, w in pairs)
    c = sum(w * math.cos(math.radians(deg)) for deg, w in pairs)
    if abs(s) < 1e-15 and abs(c) < 1e-15:
        return None
    deg = math.degrees(math.atan2(s, c)) % 360.0
    return 0.0 if deg >= 360.0 else deg


def _strict_sum(values: list[float | None]) -> float | None:
    """Sum values; if any contribution is missing/non-finite, return None."""
    if not values:
        return None
    total = 0.0
    for v in values:
        if not _is_finite(v):
            return None
        total += float(v)
    return total


def _combine_flags(flag_strings: list[str | None], default: str = "ok") -> str:
    tokens: set[str] = set()
    for raw in flag_strings:
        if not raw:
            continue
        for tok in raw.split("|"):
            t = tok.strip()
            if t and t != "ok":
                tokens.add(t)
    if not tokens:
        return default
    return "|".join(sorted(tokens))


def _ensure_utc_dt(val: Any) -> datetime:
    if isinstance(val, datetime):
        if val.tzinfo is None:
            return val.replace(tzinfo=timezone.utc)
        return val.astimezone(timezone.utc)
    if isinstance(val, str):
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    raise TypeError(f"Unsupported timestamp value: {val!r}")


def _iso_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return _ensure_utc_dt(dt).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def aggregate_region_rows(
    spot_rows: list[dict[str, Any]],
    mag_mean_by_feature: dict[str, float] | None = None,
    quiet_regions: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Aggregate whole_spot continuum rows into regions_enriched records.

    Caller guarantees spot_rows are filtered to feature == 'whole_spot' and obs_type == 'continuum'.
    """
    mag_lookup = mag_mean_by_feature or {}
    groups: dict[tuple[datetime, int, int], list[dict[str, Any]]] = defaultdict(list)

    for row in spot_rows:
        t = _ensure_utc_dt(row["time"])
        noaa = int(row["noaa"])
        harpnum = int(row["harpnum"])
        groups[(t, noaa, harpnum)].append(row)

    out: list[dict[str, Any]] = []

    for (t, noaa, harpnum), rows in groups.items():
        spots = len(rows)
        umbrae_vals = [r.get("umbra_count") for r in rows]
        if all(v is not None for v in umbrae_vals):
            umbrae = sum(int(v) for v in umbrae_vals)
        else:
            umbrae = sum(int(v) for v in umbrae_vals if v is not None)

        unsplit_spots = sum(
            1
            for r in rows
            if r.get("quality_flags")
            and "unsplit" in {tok.strip() for tok in str(r["quality_flags"]).split("|")}
        )

        area_msh_vals = [r.get("area_msh") for r in rows]
        area_km2_vals = [r.get("area_km2") for r in rows]
        area_msh = _strict_sum(area_msh_vals)
        area_km2 = _strict_sum(area_km2_vals)

        largest_spot_fraction = None
        if area_msh is not None and area_msh > 0.0 and all(_is_finite(v) for v in area_msh_vals):
            largest_spot_fraction = max(float(v) for v in area_msh_vals) / area_msh

        pos_flux = _strict_sum([r.get("positive_flux_mx") for r in rows])
        neg_flux = _strict_sum([r.get("negative_flux_mx") for r in rows])
        signed_flux = _strict_sum([r.get("signed_flux_mx") for r in rows])
        unsigned_flux = _strict_sum([r.get("unsigned_flux_mx") for r in rows])
        flux_imbalance = None
        if signed_flux is not None and unsigned_flux is not None and unsigned_flux > 0.0:
            flux_imbalance = signed_flux / unsigned_flux

        def weighted_field(col: str) -> list[tuple[float, float]]:
            pairs: list[tuple[float, float]] = []
            for r in rows:
                v = r.get(col)
                w = r.get("area_msh")
                if _is_finite(v) and _is_finite(w) and float(w) > 0.0:
                    pairs.append((float(v), float(w)))
            return pairs

        x_aw = _weighted_mean(weighted_field("x_arcsec"))
        y_aw = _weighted_mean(weighted_field("y_arcsec"))
        r_aw = math.hypot(x_aw, y_aw) if (x_aw is not None and y_aw is not None) else None
        lat_aw = _weighted_mean(weighted_field("lat_deg"))
        lcm_aw = _weighted_mean(weighted_field("lcm_deg"))
        lon_aw = _circular_weighted_mean_deg(weighted_field("lon_deg"))
        mu_aw = _weighted_mean(weighted_field("mu"))
        contrast_aw = _weighted_mean(weighted_field("intensity_contrast"))

        mag_pairs: list[tuple[float, float]] = []
        for r in rows:
            fid = r.get("feature_id")
            w = r.get("area_msh")
            mv = mag_lookup.get(fid) if fid else None
            if _is_finite(mv) and _is_finite(w) and float(w) > 0.0:
                mag_pairs.append((float(mv), float(w)))
        mean_field_g = _weighted_mean(mag_pairs)

        xs = [float(r["x_arcsec"]) for r in rows if _is_finite(r.get("x_arcsec"))]
        ys = [float(r["y_arcsec"]) for r in rows if _is_finite(r.get("y_arcsec"))]

        out.append(
            {
                "time": t,
                "noaa": noaa,
                "harpnum": harpnum,
                "spots": spots,
                "umbrae": umbrae,
                "unsplit_spots": unsplit_spots,
                "area_msh": area_msh,
                "area_km2": area_km2,
                "largest_spot_fraction": largest_spot_fraction,
                "positive_flux_mx": pos_flux,
                "negative_flux_mx": neg_flux,
                "signed_flux_mx": signed_flux,
                "unsigned_flux_mx": unsigned_flux,
                "flux_imbalance": flux_imbalance,
                "x_arcsec": x_aw,
                "y_arcsec": y_aw,
                "r_arcsec": r_aw,
                "lat_deg": lat_aw,
                "lcm_deg": lcm_aw,
                "lon_deg": lon_aw,
                "mu_aw": mu_aw,
                "x_arcsec_min": min(xs) if xs else None,
                "x_arcsec_max": max(xs) if xs else None,
                "y_arcsec_min": min(ys) if ys else None,
                "y_arcsec_max": max(ys) if ys else None,
                "contrast_aw": contrast_aw,
                "mean_field_g": mean_field_g,
                "quality_flags": _combine_flags([r.get("quality_flags") for r in rows]),
            }
        )

    # Preserve quiet patches (spots == 0) from regions.parquet with NULL geometry/ratios/extrema.
    for q in quiet_regions or []:
        t = _ensure_utc_dt(q["time"])
        noaa = int(q["noaa"])
        harpnum = int(q["harpnum"])
        if (t, noaa, harpnum) in groups:
            continue
        out.append(
            {
                "time": t,
                "noaa": noaa,
                "harpnum": harpnum,
                "spots": 0,
                "umbrae": 0,
                "unsplit_spots": 0,
                "area_msh": 0.0 if q.get("area_msh") == 0 else q.get("area_msh"),
                "area_km2": 0.0 if q.get("area_msh") == 0 else None,
                "largest_spot_fraction": None,
                "positive_flux_mx": q.get("positive_flux_mx"),
                "negative_flux_mx": q.get("negative_flux_mx"),
                "signed_flux_mx": q.get("signed_flux_mx"),
                "unsigned_flux_mx": q.get("unsigned_flux_mx"),
                "flux_imbalance": None,
                "x_arcsec": None,
                "y_arcsec": None,
                "r_arcsec": None,
                "lat_deg": None,
                "lcm_deg": None,
                "lon_deg": None,
                "mu_aw": None,
                "x_arcsec_min": None,
                "x_arcsec_max": None,
                "y_arcsec_min": None,
                "y_arcsec_max": None,
                "contrast_aw": None,
                "mean_field_g": None,
                "quality_flags": _combine_flags([q.get("quality_flags")], default="no_spots"),
            }
        )

    out.sort(key=lambda r: (r["time"], r["harpnum"], r["noaa"]))
    return out


def parquet_file_entry(path: Path, role: str, time_col: str | None = "time") -> dict[str, Any]:
    pf = pq.ParquetFile(path)
    rows = pf.metadata.num_rows
    start_utc = None
    end_utc = None
    if time_col and time_col in pf.schema_arrow.names and rows > 0:
        col = pq.read_table(path, columns=[time_col]).column(time_col).to_pylist()
        valid = [_ensure_utc_dt(v) for v in col if v is not None]
        if valid:
            start_utc = _iso_utc(min(valid))
            end_utc = _iso_utc(max(valid))
    return {
        "name": path.name,
        "role": role,
        "start_utc": start_utc,
        "end_utc": end_utc,
        "rows": rows,
        "row_groups": pf.metadata.num_row_groups,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def write_regions_enriched(path: Path, rows: list[dict[str, Any]], row_group_size: int = 50_000) -> Path:
    table = pa.Table.from_pylist(rows, schema=REGIONS_ENRICHED_SCHEMA)
    pq.write_table(
        table,
        path,
        compression="zstd",
        row_group_size=row_group_size,
        write_statistics=True,
    )
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--catalog",
        nargs="+",
        required=True,
        help="Path(s) to SSC catalog.parquet or sharded ssc_spots_XXXX.parquet files.",
    )
    parser.add_argument("--regions", help="Optional path to regions.parquet for quiet patches.")
    parser.add_argument("--coverage", help="Optional path to coverage.parquet to include in manifest.")
    parser.add_argument("--out-dir", required=True, help="Output directory for regions_enriched.parquet & manifest.json.")
    parser.add_argument("--row-group-size", type=int, default=50_000)
    parser.add_argument("--data-base-url", default="./")
    parser.add_argument("--zenodo-doi", default="")
    parser.add_argument("--ssc-version", default="0.4.1")
    parser.add_argument("--model-sha256", default="d4d03268110740b212e96a269be2632a65a12aa128439a03ada730e15ff53cd2")
    parser.add_argument("--dataset-label", default="SSC catalogue")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    spot_rows: list[dict[str, Any]] = []
    mag_mean_by_feature: dict[str, float] = {}
    shard_entries: list[dict[str, Any]] = []

    for cat_path_str in args.catalog:
        cat_path = Path(cat_path_str)
        tbl = pq.read_table(cat_path)
        for row in tbl.to_pylist():
            feature = row.get("feature")
            obs_type = row.get("obs_type")
            if feature == "whole_spot" and obs_type == "continuum":
                spot_rows.append(row)
            elif feature == "whole_spot" and obs_type == "magnetogram":
                fid = row.get("feature_id")
                mv = row.get("mean")
                if fid and _is_finite(mv):
                    mag_mean_by_feature[fid] = float(mv)
        shard_entries.append(parquet_file_entry(cat_path, role="spots", time_col="time"))

    quiet_regions: list[dict[str, Any]] = []
    if args.regions:
        rtbl = pq.read_table(Path(args.regions))
        for row in rtbl.to_pylist():
            if int(row.get("spots") or 0) == 0:
                quiet_regions.append(row)

    enriched = aggregate_region_rows(
        spot_rows=spot_rows,
        mag_mean_by_feature=mag_mean_by_feature,
        quiet_regions=quiet_regions,
    )
    enriched_path = out_dir / "regions_enriched.parquet"
    write_regions_enriched(enriched_path, enriched, row_group_size=args.row_group_size)

    files = [parquet_file_entry(enriched_path, role="regions_enriched", time_col="time")]
    if args.coverage:
        cov_path = Path(args.coverage)
        cov_time_col = "slot" if "slot" in pq.ParquetFile(cov_path).schema_arrow.names else "time"
        files.append(parquet_file_entry(cov_path, role="coverage", time_col=cov_time_col))
    files.extend(shard_entries)

    manifest = {
        "schema_version": "2.5",
        "ssc_version": args.ssc_version,
        "model_sha256": args.model_sha256,
        "zenodo_doi": args.zenodo_doi,
        "data_base_url": args.data_base_url,
        "helioviewer_check_closest_image": False,
        "is_demo": False,
        "dataset_label": args.dataset_label,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": files,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {enriched_path} ({len(enriched)} rows) and manifest.json ({len(files)} files)")


if __name__ == "__main__":
    main()
