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


VALID_MAG_UNITS = {"g", "gauss", "mx/cm2", "mx/cm^2"}
FLUX_COLS = ("positive_flux_mx", "negative_flux_mx", "signed_flux_mx", "unsigned_flux_mx")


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
    *,
    mag_rows_by_group: dict[tuple[datetime, int, int], list[dict[str, Any]]] | None = None,
    group_flags_by_key: dict[tuple[datetime, int, int], list[str | None]] | None = None,
    umbra_count_by_key: dict[tuple[datetime, int, int], int] | None = None,
) -> list[dict[str, Any]]:
    """Aggregate whole_spot continuum rows into regions_enriched records.

    Caller guarantees spot_rows are filtered to feature == 'whole_spot' and obs_type == 'continuum'.
    When mag_rows_by_group is provided, magnetogram fluxes are summed from those rows
    (matching ssc.analysis.aggregate_enriched) rather than from continuum rows.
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
        key = (t, noaa, harpnum)
        spots = len(rows)
        if umbra_count_by_key is not None and key in umbra_count_by_key:
            umbrae = umbra_count_by_key[key]
        else:
            umbrae = sum(int(r["umbra_count"]) for r in rows if r.get("umbra_count") is not None)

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

        if mag_rows_by_group is not None:
            mrows = mag_rows_by_group.get(key, [])
            if len(mrows) == spots:
                pos_flux, neg_flux, signed_flux, unsigned_flux = (
                    _strict_sum([mr.get(col) for mr in mrows]) for col in FLUX_COLS
                )
            else:
                pos_flux = neg_flux = signed_flux = unsigned_flux = None
        else:
            pos_flux, neg_flux, signed_flux, unsigned_flux = (
                _strict_sum([r.get(col) for r in rows]) for col in FLUX_COLS
            )
        flux_imbalance = None
        if signed_flux is not None and unsigned_flux is not None and unsigned_flux > 0.0:
            flux_imbalance = signed_flux / unsigned_flux

        def weighted_field(col: str, group_rows: list[dict[str, Any]] = rows) -> list[tuple[float, float]]:
            pairs: list[tuple[float, float]] = []
            for r in group_rows:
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

        if group_flags_by_key is not None:
            raw_flags = [raw or "unassessed" for raw in group_flags_by_key.get(key, [])]
        else:
            raw_flags = [r.get("quality_flags") for r in rows]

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
                "quality_flags": _combine_flags(raw_flags),
            }
        )

    # Preserve quiet patches (spots == 0) from regions.parquet with NULL geometry/ratios/extrema.
    seen_quiet: set[tuple[datetime, int, int]] = set()
    for q in quiet_regions or []:
        t = _ensure_utc_dt(q["time"])
        noaa = int(q["noaa"])
        harpnum = int(q["harpnum"])
        qkey = (t, noaa, harpnum)
        if qkey in groups or qkey in seen_quiet:
            continue
        seen_quiet.add(qkey)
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

    out.sort(key=lambda r: (r["time"], r["noaa"], r["harpnum"]))
    return out


def parquet_file_entry(path: Path, role: str, time_col: str | None = "time") -> dict[str, Any]:
    pf = pq.ParquetFile(path)
    rows = pf.metadata.num_rows
    min_dt: datetime | None = None
    max_dt: datetime | None = None
    if time_col and time_col in pf.schema_arrow.names and rows > 0:
        for batch in pf.iter_batches(columns=[time_col]):
            for v in batch.column(0).to_pylist():
                if v is None:
                    continue
                dt = _ensure_utc_dt(v)
                if min_dt is None or dt < min_dt:
                    min_dt = dt
                if max_dt is None or dt > max_dt:
                    max_dt = dt
    return {
        "name": path.name,
        "role": role,
        "start_utc": _iso_utc(min_dt),
        "end_utc": _iso_utc(max_dt),
        "rows": rows,
        "row_groups": pf.metadata.num_row_groups,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def write_regions_enriched(path: Path, rows: list[dict[str, Any]], row_group_size: int = 10_000) -> Path:
    table = pa.Table.from_pylist(rows, schema=REGIONS_ENRICHED_SCHEMA)
    pq.write_table(
        table,
        path,
        compression="zstd",
        row_group_size=row_group_size,
        write_statistics=True,
    )
    return path


def _detect_coverage_time_col(cov_path: Path) -> str | None:
    names = set(pq.ParquetFile(cov_path).schema_arrow.names)
    for candidate in ("requested_utc", "slot", "time_utc", "time"):
        if candidate in names:
            return candidate
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--catalog",
        nargs="+",
        required=True,
        help="Path(s) to SSC catalog.parquet or sharded ssc_spots_XXXX.parquet files.",
    )
    parser.add_argument(
        "--regions",
        nargs="*",
        default=None,
        help="Optional path(s) to regions.parquet for quiet patches.",
    )
    parser.add_argument("--coverage", help="Optional path to coverage.parquet to include in manifest.")
    parser.add_argument("--out-dir", required=True, help="Output directory for regions_enriched.parquet and manifest.json.")
    parser.add_argument("--row-group-size", type=int, default=10_000)
    parser.add_argument("--data-base-url", default="./")
    parser.add_argument("--catalogue-version", default=None, help="Optional catalogue release version (e.g. catalog-v0.1).")
    parser.add_argument("--zenodo-doi", default="PENDING")
    parser.add_argument("--ssc-version", default="0.4.7")
    parser.add_argument("--model-sha256", default="d4d03268110740b212e96a269be2632a65a12aa128439a03ada730e15ff53cd2")
    parser.add_argument("--dataset-label", default="SSC catalogue")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_dir_resolved = out_dir.resolve()

    spot_rows: list[dict[str, Any]] = []
    mag_mean_by_feature: dict[str, float] = {}
    mag_rows_by_group: dict[tuple[datetime, int, int], list[dict[str, Any]]] = defaultdict(list)
    group_flags_by_key: dict[tuple[datetime, int, int], list[str | None]] = defaultdict(list)
    umbra_count_by_key: dict[tuple[datetime, int, int], int] = {}
    shard_entries: list[dict[str, Any]] = []

    for cat_path_str in args.catalog:
        cat_path = Path(cat_path_str)
        pf = pq.ParquetFile(cat_path)
        for batch in pf.iter_batches():
            for row in batch.to_pylist():
                key = (_ensure_utc_dt(row["time"]), int(row["noaa"]), int(row["harpnum"]))
                group_flags_by_key[key].append(row.get("quality_flags"))
                umbra_count_by_key.setdefault(key, 0)
                feature = row.get("feature")
                obs_type = row.get("obs_type")
                if feature == "whole_spot" and obs_type == "continuum":
                    spot_rows.append(row)
                elif feature == "umbra" and obs_type == "continuum":
                    umbra_count_by_key[key] += 1
                elif feature == "whole_spot" and obs_type == "magnetogram":
                    mag_rows_by_group[key].append(row)
                    fid = row.get("feature_id")
                    mv = row.get("mean")
                    unit = str(row.get("unit") or "").strip().lower()
                    if fid and _is_finite(mv) and (not unit or unit in VALID_MAG_UNITS):
                        mag_mean_by_feature[fid] = float(mv)
        shard_entries.append(parquet_file_entry(cat_path, role="spots", time_col="time"))

    quiet_regions: list[dict[str, Any]] = []
    region_paths = [Path(p) for p in (args.regions or [])]
    for rpath in region_paths:
        rpf = pq.ParquetFile(rpath)
        for batch in rpf.iter_batches():
            for row in batch.to_pylist():
                if int(row.get("spots") or 0) == 0:
                    quiet_regions.append(row)

    enriched = aggregate_region_rows(
        spot_rows=spot_rows,
        mag_mean_by_feature=mag_mean_by_feature,
        quiet_regions=quiet_regions,
        mag_rows_by_group=mag_rows_by_group,
        group_flags_by_key=group_flags_by_key,
        umbra_count_by_key=umbra_count_by_key,
    )
    enriched_path = out_dir / "regions_enriched.parquet"
    write_regions_enriched(enriched_path, enriched, row_group_size=args.row_group_size)

    files = [parquet_file_entry(enriched_path, role="regions_enriched", time_col="time")]
    if len(region_paths) == 1 and region_paths[0].resolve().parent == out_dir_resolved:
        files.append(parquet_file_entry(region_paths[0], role="regions", time_col="time"))
    elif (out_dir / "regions.parquet").is_file():
        files.append(parquet_file_entry(out_dir / "regions.parquet", role="regions", time_col="time"))
    if args.coverage:
        cov_path = Path(args.coverage)
        cov_time_col = _detect_coverage_time_col(cov_path)
        files.append(parquet_file_entry(cov_path, role="coverage", time_col=cov_time_col))
    files.extend(shard_entries)

    manifest: dict[str, Any] = {}
    if args.catalogue_version:
        manifest["catalogue_version"] = args.catalogue_version
    manifest.update(
        {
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
    )
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {enriched_path} ({len(enriched)} rows) and manifest.json ({len(files)} files)")


if __name__ == "__main__":
    main()
