#!/usr/bin/env python3
"""Automated integrity, schema, ordering, and cross-table checks for SSC Parquet catalogues.

Works with stdlib + pyarrow only. Supports both prototype/demo bundles (default)
and strict release gating (--strict-release) before publishing a catalog-vX.Y tag.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

GITHUB_FILE_LIMIT_BYTES = 2 * 1024**3  # 2 GiB per release asset
ZENODO_TOTAL_LIMIT_BYTES = 50 * 1000**3  # 50 GB per record (decimal GB)
ZENODO_MAX_FILES = 100

REQUIRED_MANIFEST_KEYS = (
    "schema_version",
    "ssc_version",
    "model_sha256",
    "zenodo_doi",
    "generated_utc",
    "files",
)
REQUIRED_FILE_KEYS = ("name", "role", "rows", "bytes", "sha256")
ALLOWED_ROLES = frozenset({"spots", "regions_enriched", "regions", "coverage"})
SINGLETON_ROLES = frozenset({"regions_enriched", "regions", "coverage"})
REQUIRED_SPOT_ID_COLS = ("spot_key", "feature_id", "time", "noaa", "harpnum", "obs_type", "feature")
VALID_COVERAGE_STATUSES = frozenset(
    {
        "detections",
        "no_spots",
        "no_numbered_harp",
        "missing_continuum",
        "missing_magnetogram",
        "missing_harp",
        "rejected_quality",
        "failed",
        "pending",
    }
)

_TS = pa.timestamp("us", tz="UTC")
_STR = pa.string()
_I64 = pa.int64()
_F64 = pa.float64()

EXPECTED_SPOT_SCHEMA = pa.schema(
    [
        ("spot_key", _STR),
        ("feature_id", _STR),
        ("time", _TS),
        ("noaa", _I64),
        ("harpnum", _I64),
        ("obs_type", _STR),
        ("quantity", _STR),
        ("unit", _STR),
        ("n_pixels", _I64),
        ("n_valid", _I64),
        ("valid_fraction", _F64),
        ("feature", _STR),
        ("spot_id", _I64),
        ("parent_spot_id", _I64),
        ("x_arcsec", _F64),
        ("y_arcsec", _F64),
        ("r_arcsec", _F64),
        ("theta_deg", _F64),
        ("lat_deg", _F64),
        ("lon_deg", _F64),
        ("lcm_deg", _F64),
        ("area_deg2", _F64),
        ("area_msh", _F64),
        ("area_km2", _F64),
        ("spherical_area_deg2", _F64),
        ("spherical_area_msh", _F64),
        ("spherical_area_km2", _F64),
        ("sum", _F64),
        ("mean", _F64),
        ("min", _F64),
        ("max", _F64),
        ("std", _F64),
        ("area_method", _STR),
        ("positive_flux_mx", _F64),
        ("negative_flux_mx", _F64),
        ("signed_flux_mx", _F64),
        ("unsigned_flux_mx", _F64),
        ("flux_valid_fraction", _F64),
        ("magnetic_x_px", _F64),
        ("magnetic_y_px", _F64),
        ("flux_imbalance", _F64),
        ("centroid_offset_px", _F64),
        ("boundary_field_g", _F64),
        ("field_skewness", _F64),
        ("field_excess_kurtosis", _F64),
        ("diameter_km", _F64),
        ("perimeter_px", _F64),
        ("circularity", _F64),
        ("eccentricity", _F64),
        ("orientation_deg", _F64),
        ("x_px", _F64),
        ("y_px", _F64),
        ("umbra_count", _I64),
        ("umbra_fraction", _F64),
        ("solidity", _F64),
        ("convexity", _F64),
        ("mu", _F64),
        ("limb_distance_arcsec", _F64),
        ("touches_boundary", _I64),
        ("has_umbra", _I64),
        ("area_disagreement", _F64),
        ("nn_mean_probability", _F64),
        ("nn_boundary_probability", _F64),
        ("quality_flags", _STR),
        ("background_intensity", _F64),
        ("intensity_contrast", _F64),
        ("boundary_intensity", _F64),
        ("intensity_skewness", _F64),
        ("intensity_excess_kurtosis", _F64),
    ]
)

EXPECTED_REGIONS_SCHEMA = pa.schema(
    [
        ("time", _TS),
        ("noaa", _I64),
        ("harpnum", _I64),
        ("spots", _I64),
        ("umbrae", _I64),
        ("area_msh", _F64),
        ("positive_flux_mx", _F64),
        ("negative_flux_mx", _F64),
        ("signed_flux_mx", _F64),
        ("unsigned_flux_mx", _F64),
        ("quality_flags", _STR),
    ]
)

EXPECTED_REGIONS_ENRICHED_SCHEMA = pa.schema(
    [
        ("time", _TS),
        ("noaa", _I64),
        ("harpnum", _I64),
        ("spots", _I64),
        ("umbrae", _I64),
        ("unsplit_spots", _I64),
        ("area_msh", _F64),
        ("area_km2", _F64),
        ("largest_spot_fraction", _F64),
        ("positive_flux_mx", _F64),
        ("negative_flux_mx", _F64),
        ("signed_flux_mx", _F64),
        ("unsigned_flux_mx", _F64),
        ("flux_imbalance", _F64),
        ("x_arcsec", _F64),
        ("y_arcsec", _F64),
        ("r_arcsec", _F64),
        ("lat_deg", _F64),
        ("lcm_deg", _F64),
        ("lon_deg", _F64),
        ("mu_aw", _F64),
        ("x_arcsec_min", _F64),
        ("x_arcsec_max", _F64),
        ("y_arcsec_min", _F64),
        ("y_arcsec_max", _F64),
        ("contrast_aw", _F64),
        ("mean_field_g", _F64),
        ("quality_flags", _STR),
    ]
)

CROSS_CHECK_COLS = (
    "time",
    "noaa",
    "harpnum",
    "spots",
    "umbrae",
    "area_msh",
    "positive_flux_mx",
    "negative_flux_mx",
    "signed_flux_mx",
    "unsigned_flux_mx",
    "quality_flags",
)
CROSS_CHECK_FLOAT_COLS = frozenset(
    {
        "area_msh",
        "positive_flux_mx",
        "negative_flux_mx",
        "signed_flux_mx",
        "unsigned_flux_mx",
    }
)


def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


def parse_utc(value: datetime | str) -> datetime:
    """Parse a datetime or ISO-8601 string and always return a UTC-aware datetime."""
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    text = str(value).strip().replace(" ", "T")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def check_compressions(pf: pq.ParquetFile, name: str, errors: list[str]) -> None:
    for rg_idx in range(pf.num_row_groups):
        rg = pf.metadata.row_group(rg_idx)
        comps = {rg.column(i).compression.upper() for i in range(rg.num_columns)}
        if comps - {"ZSTD"}:
            errors.append(f"{name} rg {rg_idx}: expected ZSTD compression, found {sorted(comps)}")


def check_all_floats_finite(table: pa.Table, name: str, errors: list[str]) -> None:
    for field in table.schema:
        if not pa.types.is_floating(field.type):
            continue
        valid = pc.drop_null(table[field.name])
        if len(valid) == 0:
            continue
        finite = pc.is_finite(valid)
        nonfinite = len(valid) - int(pc.sum(finite.cast(pa.int64())).as_py() or 0)
        if nonfinite:
            errors.append(f"{name}: column '{field.name}' has {nonfinite} non-finite value(s)")


def check_range(
    table: pa.Table,
    col: str,
    lo: float | None,
    hi: float | None,
    name: str,
    errors: list[str],
    *,
    hi_exclusive: bool = False,
) -> None:
    if col not in table.column_names:
        return
    valid = pc.drop_null(table[col])
    if len(valid) == 0:
        return
    if pa.types.is_floating(valid.type):
        finite = pc.is_finite(valid)
        valid = pc.filter(valid, finite)
        if len(valid) == 0:
            return
    mm = pc.min_max(valid).as_py()
    if lo is not None and mm["min"] < lo:
        errors.append(f"{name}: column '{col}' min {mm['min']} < {lo}")
    if hi is not None:
        if hi_exclusive and mm["max"] >= hi:
            errors.append(f"{name}: column '{col}' max {mm['max']} >= {hi}")
        elif not hi_exclusive and mm["max"] > hi:
            errors.append(f"{name}: column '{col}' max {mm['max']} > {hi}")


def check_time_bounds(
    entry: dict[str, Any],
    actual_min: datetime | None,
    actual_max: datetime | None,
    name: str,
    errors: list[str],
    *,
    strict_release: bool,
) -> None:
    rows = entry.get("rows", 0)
    if rows == 0 or actual_min is None or actual_max is None:
        return
    start_raw = entry.get("start_utc")
    end_raw = entry.get("end_utc")
    if start_raw in (None, "") or end_raw in (None, ""):
        if strict_release:
            errors.append(f"{name}: manifest entry missing start_utc/end_utc")
        return
    try:
        exp_start = parse_utc(start_raw)
        exp_end = parse_utc(end_raw)
    except ValueError as exc:
        errors.append(f"{name}: invalid manifest start_utc/end_utc ({exc})")
        return
    if actual_min.replace(microsecond=0) != exp_start.replace(microsecond=0):
        errors.append(f"{name}: start_utc mismatch (actual={actual_min.isoformat()}, manifest={exp_start.isoformat()})")
    if actual_max.replace(microsecond=0) != exp_end.replace(microsecond=0):
        errors.append(f"{name}: end_utc mismatch (actual={actual_max.isoformat()}, manifest={exp_end.isoformat()})")


def check_schema_exact(
    actual: pa.Schema,
    expected: pa.Schema,
    name: str,
    errors: list[str],
    warnings: list[str],
    *,
    order_is_warning: bool = False,
) -> None:
    expected_map = {f.name: f.type for f in expected}
    actual_map = {f.name: f.type for f in actual}
    for col, exp_type in expected_map.items():
        if col not in actual_map:
            errors.append(f"{name}: missing required column '{col}'")
        elif actual_map[col] != exp_type:
            errors.append(f"{name}: column '{col}' type {actual_map[col]} != {exp_type}")
    extra = [c for c in actual.names if c not in expected_map]
    if extra:
        errors.append(f"{name}: unexpected extra column(s) {extra}")
    if set(actual.names) == set(expected.names) and actual.names != expected.names:
        target = warnings if order_is_warning else errors
        target.append(f"{name}: column order differs from canonical SSC schema")


def _values_close(a: Any, b: Any, *, rel_tol: float = 1e-9, abs_tol: float = 1e-12) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    if isinstance(a, float) and isinstance(b, float):
        if math.isnan(a) or math.isnan(b):
            return False
        return math.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)
    return a == b


def _validate_region_table(
    entry: dict[str, Any],
    directory: Path,
    expected_schema: pa.Schema,
    required_nonnull: tuple[str, ...],
    *,
    is_enriched: bool,
    is_demo: bool,
    strict_release: bool,
    errors: list[str],
    warnings: list[str],
) -> tuple[pa.Table | None, dict[datetime, int]]:
    name = entry["name"]
    fpath = directory / name
    if not fpath.exists():
        return None, {}
    pf = pq.ParquetFile(fpath)
    if pf.metadata.num_rows != entry["rows"]:
        errors.append(f"{name}: row mismatch (actual={pf.metadata.num_rows}, manifest={entry['rows']})")
    if "row_groups" in entry and pf.metadata.num_row_groups != entry["row_groups"]:
        errors.append(
            f"{name}: row_groups mismatch (actual={pf.metadata.num_row_groups}, manifest={entry['row_groups']})"
        )
    check_compressions(pf, name, errors)
    check_schema_exact(pf.schema_arrow, expected_schema, name, errors, warnings)

    table = pf.read()
    for col in required_nonnull:
        if col in table.column_names and table[col].null_count:
            errors.append(f"{name}: column '{col}' has {table[col].null_count} null(s)")
    check_all_floats_finite(table, name, errors)

    spots_by_time: dict[datetime, int] = {}
    if len(table) > 0 and "time" in table.column_names and {"noaa", "harpnum"}.issubset(table.column_names):
        times = [parse_utc(t) if t is not None else None for t in table["time"].to_pylist()]
        noaas = table["noaa"].to_pylist()
        harps = table["harpnum"].to_pylist()
        spots_col = table["spots"].to_pylist() if "spots" in table.column_names else [0] * len(table)

        valid_times = [t for t in times if t is not None]
        if valid_times:
            check_time_bounds(
                entry,
                min(valid_times),
                max(valid_times),
                name,
                errors,
                strict_release=strict_release,
            )

        seen_keys: set[tuple[datetime, int, int]] = set()
        dup_keys = 0
        time_back = False
        order_warned = False
        for i in range(len(table)):
            t, n, h = times[i], noaas[i], harps[i]
            if t is not None and spots_col[i] is not None:
                spots_by_time[t] = spots_by_time.get(t, 0) + int(spots_col[i])
            if t is not None and n is not None and h is not None:
                key = (t, int(n), int(h))
                if key in seen_keys:
                    dup_keys += 1
                else:
                    seen_keys.add(key)
            if i > 0 and times[i - 1] is not None and t is not None:
                if t < times[i - 1] and not time_back:
                    errors.append(f"{name}: unsorted time ({t.isoformat()} < {times[i - 1].isoformat()})")
                    time_back = True
                elif (
                    t == times[i - 1]
                    and not order_warned
                    and noaas[i - 1] is not None
                    and harps[i - 1] is not None
                    and n is not None
                    and h is not None
                    and (int(n), int(h)) < (int(noaas[i - 1]), int(harps[i - 1]))
                ):
                    msg = f"{name}: intra-timestamp rows not sorted by (noaa, harpnum)"
                    (warnings if (is_demo and not strict_release) else errors).append(msg)
                    order_warned = True
        if dup_keys:
            errors.append(f"{name}: {dup_keys} duplicate (time, noaa, harpnum) key(s)")

    check_range(table, "spots", 0, None, name, errors)
    check_range(table, "umbrae", 0, None, name, errors)
    check_range(table, "area_msh", 0.0, None, name, errors)
    if is_enriched:
        check_range(table, "unsplit_spots", 0, None, name, errors)
        check_range(table, "area_km2", 0.0, None, name, errors)
        check_range(table, "largest_spot_fraction", 0.0, 1.0 + 1e-9, name, errors)
        check_range(table, "lat_deg", -90.0, 90.0, name, errors)
        check_range(table, "lon_deg", 0.0, 360.0, name, errors, hi_exclusive=True)
        check_range(table, "mu_aw", 0.0, 1.0 + 1e-9, name, errors)
        check_range(table, "flux_imbalance", -1.0 - 1e-9, 1.0 + 1e-9, name, errors)

        if {"unsplit_spots", "spots"}.issubset(table.column_names):
            unsplit_vals = table["unsplit_spots"].to_pylist()
            spots_vals = table["spots"].to_pylist()
            bad_unsplit = sum(
                1
                for u, s in zip(unsplit_vals, spots_vals, strict=True)
                if u is not None and s is not None and u > s
            )
            if bad_unsplit:
                errors.append(f"{name}: {bad_unsplit} row(s) with unsplit_spots > spots")

        for axis in ("x_arcsec", "y_arcsec"):
            cmin, cmax = f"{axis}_min", f"{axis}_max"
            if {cmin, axis, cmax}.issubset(table.column_names):
                bad_bounds = 0
                for lo_v, mid_v, hi_v in zip(
                    table[cmin].to_pylist(),
                    table[axis].to_pylist(),
                    table[cmax].to_pylist(),
                    strict=True,
                ):
                    if lo_v is None or mid_v is None or hi_v is None:
                        continue
                    if lo_v > mid_v + 1e-6 or mid_v > hi_v + 1e-6:
                        bad_bounds += 1
                if bad_bounds:
                    errors.append(f"{name}: {bad_bounds} row(s) violate {cmin} <= {axis} <= {cmax}")

    return table, spots_by_time


def verify(
    directory: Path,
    manifest_path: Path,
    *,
    strict_release: bool = False,
    expected_version: str | None = None,
    cadence_min: int | None = None,
    skip_dup_keys: bool = False,
    compare_manifest: Path | None = None,
) -> tuple[list[str], list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not manifest_path.exists():
        return [f"manifest not found: {manifest_path}"], [], {}

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for key in REQUIRED_MANIFEST_KEYS:
        if key not in manifest or manifest[key] in (None, ""):
            errors.append(f"manifest missing required key: {key}")

    is_demo = bool(manifest.get("is_demo"))
    cat_ver = manifest.get("catalogue_version")
    if strict_release:
        if not cat_ver:
            errors.append("manifest missing required release key: catalogue_version")
        doi = str(manifest.get("zenodo_doi", ""))
        if not doi or "PENDING" in doi.upper() or "XXXX" in doi.upper():
            errors.append(f"manifest zenodo_doi is not finalised: {doi!r}")
        if is_demo:
            errors.append("manifest has is_demo=true under --strict-release")

    if expected_version and cat_ver != expected_version:
        errors.append(
            f"catalogue_version mismatch: manifest has {cat_ver!r}, expected {expected_version!r}"
        )

    files = manifest.get("files", [])
    if not isinstance(files, list) or not files:
        errors.append("manifest 'files' must be a non-empty list")
        return errors, warnings, {}

    listed_names: set[str] = set()
    total_bytes = 0
    spot_entries: list[dict[str, Any]] = []
    enriched_entry: dict[str, Any] | None = None
    regions_entry: dict[str, Any] | None = None
    coverage_entry: dict[str, Any] | None = None

    for entry in files:
        if not isinstance(entry, dict):
            errors.append(f"file entry is not an object: {entry!r}")
            continue
        missing_keys = [k for k in REQUIRED_FILE_KEYS if k not in entry]
        if missing_keys:
            errors.append(f"file entry missing key(s) {missing_keys}: {entry}")
            continue
        name = entry["name"]
        role = entry["role"]
        if name in listed_names:
            errors.append(f"duplicate file entry in manifest: {name}")
            continue
        listed_names.add(name)
        if role not in ALLOWED_ROLES:
            errors.append(f"{name}: unknown role {role!r}; expected one of {sorted(ALLOWED_ROLES)}")

        fpath = directory / name
        if not fpath.exists():
            errors.append(f"listed file missing: {name}")
            continue
        actual_bytes = fpath.stat().st_size
        total_bytes += actual_bytes
        if actual_bytes != entry["bytes"]:
            errors.append(f"{name}: byte mismatch (actual={actual_bytes}, manifest={entry['bytes']})")
        actual_sha = sha256_file(fpath)
        if actual_sha != entry["sha256"]:
            errors.append(f"{name}: sha256 mismatch")
        if actual_bytes >= GITHUB_FILE_LIMIT_BYTES:
            errors.append(f"{name}: size {actual_bytes} bytes exceeds GitHub Releases 2 GiB limit")

        if role == "spots":
            spot_entries.append(entry)
        elif role == "regions_enriched":
            if enriched_entry is not None:
                errors.append(f"duplicate role 'regions_enriched': {name} (already {enriched_entry['name']})")
            else:
                enriched_entry = entry
        elif role == "regions":
            if regions_entry is not None:
                errors.append(f"duplicate role 'regions': {name} (already {regions_entry['name']})")
            else:
                regions_entry = entry
        elif role == "coverage":
            if coverage_entry is not None:
                errors.append(f"duplicate role 'coverage': {name} (already {coverage_entry['name']})")
            else:
                coverage_entry = entry

    if not spot_entries:
        errors.append("missing spot shard entry (role='spots')")
    if enriched_entry is None:
        errors.append("missing regions_enriched.parquet entry (role='regions_enriched')")
    if strict_release or not is_demo:
        if regions_entry is None:
            errors.append("missing regions.parquet entry (role='regions')")
        if coverage_entry is None:
            errors.append("missing coverage.parquet entry (role='coverage')")

    # Check for stray unlisted .parquet files
    actual_parquets = {p.name for p in directory.glob("*.parquet")}
    stray = sorted(actual_parquets - listed_names)
    if stray:
        errors.append(f"unlisted parquet file(s) in {directory}: {stray}")

    # Check Zenodo limits (include manifest.json itself in file count)
    total_files = len(listed_names) + 1
    if total_files > ZENODO_MAX_FILES:
        errors.append(f"file count {total_files} exceeds Zenodo {ZENODO_MAX_FILES}-file limit")
    if total_bytes > ZENODO_TOTAL_LIMIT_BYTES:
        errors.append(f"total size {total_bytes} bytes exceeds Zenodo 50 GB limit")

    # Verify spot shards: full 69-column schema, all row groups, ordering, duplicates, bounds
    prev_end: datetime | None = None
    first_spot_schema: pa.Schema | None = None
    seen_keys: set[str] | None = None if skip_dup_keys else set()
    dup_count = 0
    total_spot_rows = 0
    ws_cont_total = 0
    spot_times: set[datetime] = set()

    for entry in spot_entries:
        name = entry["name"]
        fpath = directory / name
        if not fpath.exists():
            continue
        pf = pq.ParquetFile(fpath)
        if pf.metadata.num_rows != entry["rows"]:
            errors.append(f"{name}: row mismatch (actual={pf.metadata.num_rows}, manifest={entry['rows']})")
        if "row_groups" in entry and pf.metadata.num_row_groups != entry["row_groups"]:
            errors.append(
                f"{name}: row_groups mismatch (actual={pf.metadata.num_row_groups}, manifest={entry['row_groups']})"
            )
        total_spot_rows += pf.metadata.num_rows
        check_compressions(pf, name, errors)

        schema = pf.schema_arrow
        check_schema_exact(
            schema,
            EXPECTED_SPOT_SCHEMA,
            name,
            errors,
            warnings,
            order_is_warning=(is_demo and not strict_release),
        )
        if first_spot_schema is None:
            first_spot_schema = schema
        elif schema != first_spot_schema:
            errors.append(f"{name}: Arrow schema differs from first spot shard")

        last_t: datetime | None = None
        shard_min_t: datetime | None = None
        shard_max_t: datetime | None = None
        for rg_idx in range(pf.num_row_groups):
            table = pf.read_row_group(rg_idx)
            rg_label = f"{name} rg {rg_idx}"
            for req in REQUIRED_SPOT_ID_COLS:
                if req in table.column_names and table[req].null_count:
                    errors.append(f"{rg_label}: column '{req}' has {table[req].null_count} null(s)")
            check_all_floats_finite(table, rg_label, errors)

            if "time" in table.column_names and len(table) > 0:
                times = [parse_utc(t) if t is not None else None for t in table["time"].to_pylist()]
                nonnull_times = [t for t in times if t is not None]
                if nonnull_times:
                    rmin, rmax = min(nonnull_times), max(nonnull_times)
                    shard_min_t = rmin if shard_min_t is None or rmin < shard_min_t else shard_min_t
                    shard_max_t = rmax if shard_max_t is None or rmax > shard_max_t else shard_max_t
                    if last_t is not None and nonnull_times[0] < last_t:
                        errors.append(
                            f"{rg_label}: time goes backwards across row group ({nonnull_times[0].isoformat()} < {last_t.isoformat()})"
                        )
                    if prev_end is not None and rg_idx == 0 and nonnull_times[0] < prev_end:
                        errors.append(
                            f"{name}: starts before previous shard ended ({nonnull_times[0].isoformat()} < {prev_end.isoformat()})"
                        )
                    for a, b in zip(nonnull_times, nonnull_times[1:], strict=False):
                        if b < a:
                            errors.append(f"{rg_label}: unsorted time ({b.isoformat()} < {a.isoformat()})")
                            break
                    last_t = nonnull_times[-1]

                if {"feature", "obs_type"}.issubset(table.column_names):
                    features = table["feature"].to_pylist()
                    obs_types = table["obs_type"].to_pylist()
                    for t_val, feat, ot in zip(times, features, obs_types, strict=True):
                        if feat == "whole_spot" and ot == "continuum":
                            ws_cont_total += 1
                            if t_val is not None:
                                spot_times.add(t_val)

            if seen_keys is not None and "spot_key" in table.column_names:
                for k in table["spot_key"].to_pylist():
                    if k in seen_keys:
                        dup_count += 1
                    else:
                        seen_keys.add(k)

            check_range(table, "area_msh", 0.0, None, rg_label, errors)
            check_range(table, "area_km2", 0.0, None, rg_label, errors)
            check_range(table, "area_deg2", 0.0, None, rg_label, errors)
            check_range(table, "lat_deg", -90.0, 90.0, rg_label, errors)
            check_range(table, "lon_deg", 0.0, 360.0, rg_label, errors)
            check_range(table, "mu", 0.0, 1.0 + 1e-9, rg_label, errors)
            check_range(table, "valid_fraction", 0.0, 1.0 + 1e-9, rg_label, errors)
            check_range(table, "umbra_fraction", 0.0, 1.0 + 1e-9, rg_label, errors)
            check_range(table, "flux_imbalance", -1.0 - 1e-9, 1.0 + 1e-9, rg_label, errors)

        check_time_bounds(
            entry,
            shard_min_t,
            shard_max_t,
            name,
            errors,
            strict_release=strict_release,
        )
        if last_t is not None:
            prev_end = last_t

    if dup_count:
        errors.append(f"duplicate spot_key count across spot shards: {dup_count}")

    # Verify regions_enriched.parquet and regions.parquet
    enriched_table: pa.Table | None = None
    en_spots_by_time: dict[datetime, int] = {}
    if enriched_entry is not None:
        enriched_table, en_spots_by_time = _validate_region_table(
            enriched_entry,
            directory,
            EXPECTED_REGIONS_ENRICHED_SCHEMA,
            ("time", "noaa", "harpnum", "spots", "umbrae", "unsplit_spots", "quality_flags"),
            is_enriched=True,
            is_demo=is_demo,
            strict_release=strict_release,
            errors=errors,
            warnings=warnings,
        )

    regions_table: pa.Table | None = None
    if regions_entry is not None:
        regions_table, _ = _validate_region_table(
            regions_entry,
            directory,
            EXPECTED_REGIONS_SCHEMA,
            ("time", "noaa", "harpnum", "spots", "umbrae", "quality_flags"),
            is_enriched=False,
            is_demo=is_demo,
            strict_release=strict_release,
            errors=errors,
            warnings=warnings,
        )

    # Cross-table check: regions vs regions_enriched
    if regions_table is not None and enriched_table is not None:
        if len(regions_table) != len(enriched_table):
            errors.append(
                f"cross-table mismatch: regions rows ({len(regions_table)}) != regions_enriched rows ({len(enriched_table)})"
            )
        else:
            r_rows = {
                (parse_utc(r["time"]), int(r["noaa"]), int(r["harpnum"])): r
                for r in regions_table.select(list(CROSS_CHECK_COLS)).to_pylist()
            }
            e_rows = {
                (parse_utc(r["time"]), int(r["noaa"]), int(r["harpnum"])): r
                for r in enriched_table.select(list(CROSS_CHECK_COLS)).to_pylist()
            }
            if set(r_rows) != set(e_rows):
                errors.append("cross-table mismatch: (time, noaa, harpnum) keys differ between regions and regions_enriched")
            else:
                mismatches: list[str] = []
                for key, rr in r_rows.items():
                    er = e_rows[key]
                    for col in CROSS_CHECK_COLS[3:]:
                        if not _values_close(rr[col], er[col]):
                            mismatches.append(f"{col} at {key[0].isoformat()} NOAA {key[1]} H{key[2]} ({rr[col]!r} vs {er[col]!r})")
                            if len(mismatches) >= 5:
                                break
                    if len(mismatches) >= 5:
                        break
                if mismatches:
                    errors.append(
                        f"cross-table mismatch between regions and regions_enriched: {'; '.join(mismatches)}"
                    )

    # Cross-table check: spots vs regions_enriched
    if enriched_table is not None and spot_entries:
        en_spot_sum = sum(int(v) for v in enriched_table["spots"].to_pylist() if v is not None)
        if ws_cont_total != en_spot_sum:
            errors.append(
                f"cross-table mismatch: spot shards whole_spot continuum count ({ws_cont_total}) != sum(regions_enriched.spots) ({en_spot_sum})"
            )
        en_active_times = {t for t, s in en_spots_by_time.items() if s > 0}
        if spot_times != en_active_times:
            errors.append(
                f"cross-table mismatch: distinct whole_spot continuum times ({len(spot_times)}) != active regions_enriched times ({len(en_active_times)})"
            )

    # Verify coverage.parquet
    cov_rows = 0
    if coverage_entry is not None and (directory / coverage_entry["name"]).exists():
        cname = coverage_entry["name"]
        cpf = pq.ParquetFile(directory / cname)
        cov_rows = cpf.metadata.num_rows
        if cov_rows != coverage_entry["rows"]:
            errors.append(f"{cname}: row mismatch (actual={cov_rows}, manifest={coverage_entry['rows']})")
        if "row_groups" in coverage_entry and cpf.metadata.num_row_groups != coverage_entry["row_groups"]:
            errors.append(
                f"{cname}: row_groups mismatch (actual={cpf.metadata.num_row_groups}, manifest={coverage_entry['row_groups']})"
            )
        check_compressions(cpf, cname, errors)
        ctab = cpf.read()

        if "status" in ctab.column_names:
            statuses = ctab["status"].to_pylist()
            null_status = sum(1 for s in statuses if s is None)
            if null_status:
                errors.append(f"{cname}: column 'status' has {null_status} null(s)")
            unknown_status = sorted({s for s in statuses if s is not None and s not in VALID_COVERAGE_STATUSES})
            if unknown_status:
                errors.append(f"{cname}: unknown status value(s) {unknown_status}")
            pending = sum(1 for s in statuses if s == "pending")
            if pending:
                msg = f"{cname}: {pending} 'pending' slot(s) remain"
                (errors if strict_release else warnings).append(msg)
        else:
            errors.append(f"{cname}: missing required column 'status'")

        if "stale" in ctab.column_names:
            stale_vals = ctab["stale"].to_pylist()
            stale_nonzero = sum(1 for v in stale_vals if v is not None and int(v) != 0)
            if stale_nonzero:
                errors.append(f"{cname}: {stale_nonzero} row(s) with stale != 0")

        tcol = (
            "requested_utc"
            if "requested_utc" in ctab.column_names
            else "slot"
            if "slot" in ctab.column_names
            else None
        )
        if tcol is None:
            errors.append(f"{cname}: missing requested_utc/slot column")
        else:
            raw_vals = ctab[tcol].to_pylist()
            null_ts = sum(1 for v in raw_vals if v is None)
            if null_ts:
                errors.append(f"{cname}: column '{tcol}' has {null_ts} null timestamp(s)")
            parsed_vals = [parse_utc(v) for v in raw_vals if v is not None]
            if parsed_vals:
                check_time_bounds(
                    coverage_entry,
                    min(parsed_vals),
                    max(parsed_vals),
                    cname,
                    errors,
                    strict_release=strict_release,
                )
                out_of_order = 0
                dup_slots = 0
                cadence_gaps = 0
                step = timedelta(minutes=cadence_min) if cadence_min else None
                for a, b in zip(parsed_vals, parsed_vals[1:], strict=False):
                    if b < a:
                        out_of_order += 1
                    elif b == a:
                        dup_slots += 1
                    elif step is not None and (b - a) != step:
                        cadence_gaps += 1
                if out_of_order:
                    errors.append(f"{cname}: {out_of_order} out-of-order timestamp transition(s) in {tcol}")
                if dup_slots:
                    errors.append(f"{cname}: {dup_slots} duplicate timestamp(s) in {tcol}")
                if cadence_gaps:
                    errors.append(f"{cname}: {cadence_gaps} cadence gap(s) != {cadence_min} min in {tcol}")

        # Cross-table check: coverage vs regions_enriched (SSC 10-column schema)
        if enriched_table is not None and {"regions", "stale", "status"}.issubset(ctab.column_names):
            cov_reg_sum = sum(
                int(r or 0)
                for r, st in zip(ctab["regions"].to_pylist(), ctab["stale"].to_pylist(), strict=True)
                if (st or 0) == 0
            )
            if cov_reg_sum != len(enriched_table):
                errors.append(
                    f"cross-table mismatch: coverage sum(regions) ({cov_reg_sum}) != regions_enriched rows ({len(enriched_table)})"
                )
            cov_det = sum(
                1
                for s, st in zip(ctab["status"].to_pylist(), ctab["stale"].to_pylist(), strict=True)
                if (st or 0) == 0 and s == "detections"
            )
            cov_quiet = sum(
                1
                for s, st in zip(ctab["status"].to_pylist(), ctab["stale"].to_pylist(), strict=True)
                if (st or 0) == 0 and s == "no_spots"
            )
            en_det = sum(1 for total_s in en_spots_by_time.values() if total_s > 0)
            en_quiet = sum(1 for total_s in en_spots_by_time.values() if total_s == 0)
            if cov_det != en_det:
                errors.append(
                    f"cross-table mismatch: coverage detections ({cov_det}) != regions_enriched active times ({en_det})"
                )
            if cov_quiet != en_quiet:
                errors.append(
                    f"cross-table mismatch: coverage no_spots ({cov_quiet}) != regions_enriched quiet times ({en_quiet})"
                )

    # Optional diff against previous manifest
    diff_summary: dict[str, list[str]] | None = None
    if compare_manifest:
        prev = json.loads(compare_manifest.read_text(encoding="utf-8"))
        prev_map = {f["name"]: f["sha256"] for f in prev.get("files", [])}
        curr_map = {f["name"]: f["sha256"] for f in files if isinstance(f, dict) and "name" in f and "sha256" in f}
        diff_summary = {
            "unchanged": sorted(k for k in curr_map if prev_map.get(k) == curr_map[k]),
            "changed": sorted(k for k in curr_map if k in prev_map and prev_map[k] != curr_map[k]),
            "added": sorted(k for k in curr_map if k not in prev_map),
            "removed": sorted(k for k in prev_map if k not in curr_map),
        }

    stats: dict[str, Any] = {
        "files": len(files),
        "total_bytes": total_bytes,
        "spot_shards": len(spot_entries),
        "spot_rows": total_spot_rows,
        "coverage_rows": cov_rows,
        "diff": diff_summary,
    }
    return errors, warnings, stats


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify an SSC Parquet catalogue bundle against manifest.json."
    )
    parser.add_argument("--dir", required=True, type=Path, help="Directory containing manifest.json and Parquet files.")
    parser.add_argument("--manifest", type=Path, default=None, help="Explicit manifest path (default: <dir>/manifest.json).")
    parser.add_argument("--strict-release", action="store_true", help="Enforce release-only checks (DOI, catalogue_version, no pending/demo).")
    parser.add_argument("--expected-version", default=None, help="Assert manifest catalogue_version equals this string (e.g. catalog-v1.0).")
    parser.add_argument("--cadence-min", type=int, default=None, help="Expected slot cadence in minutes for strict coverage continuity check.")
    parser.add_argument("--skip-dup-keys", action="store_true", help="Skip global spot_key uniqueness set (for low-RAM inspection).")
    parser.add_argument("--compare-manifest", type=Path, default=None, help="Previous manifest.json to report unchanged/changed/added/removed files.")
    args = parser.parse_args()

    manifest_path = args.manifest or (args.dir / "manifest.json")
    errors, warnings, stats = verify(
        args.dir,
        manifest_path,
        strict_release=args.strict_release,
        expected_version=args.expected_version,
        cadence_min=args.cadence_min,
        skip_dup_keys=args.skip_dup_keys,
        compare_manifest=args.compare_manifest,
    )

    if stats:
        print(
            f"Checked {stats['files']} file(s) ({stats['total_bytes'] / 1024**2:.2f} MiB) | "
            f"spots: {stats['spot_rows']} rows across {stats['spot_shards']} shard(s) | "
            f"coverage: {stats['coverage_rows']} rows"
        )
        if stats["diff"] is not None:
            d = stats["diff"]
            print(
                f"Manifest diff: unchanged={len(d['unchanged'])}, changed={len(d['changed'])}, "
                f"added={len(d['added'])}, removed={len(d['removed'])}"
            )
            for label in ("changed", "added", "removed"):
                if d[label]:
                    print(f"  {label}: {d[label]}")
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}")

    if errors:
        print(f"FAILED ({len(errors)} error(s))")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
