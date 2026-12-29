#!/usr/bin/env python3
"""Automated integrity, schema, ordering, and sanity checks for SSC Parquet catalogues.

Works with stdlib + pyarrow only. Supports both prototype/demo bundles (default)
and strict release gating (--strict-release) before publishing a catalog-vX.Y tag.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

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
REQUIRED_SPOT_ID_COLS = ("spot_key", "feature_id", "time", "noaa", "harpnum", "obs_type", "feature")
CORE_SPOT_TYPES = {
    "spot_key": pa.string(),
    "feature_id": pa.string(),
    "time": pa.timestamp("us", tz="UTC"),
    "noaa": pa.int64(),
    "harpnum": pa.int64(),
    "obs_type": pa.string(),
    "feature": pa.string(),
}


def sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


def parse_utc(value: str) -> datetime:
    text = value.replace("Z", "+00:00")
    return datetime.fromisoformat(text)


def check_compressions(pf: pq.ParquetFile, name: str, errors: list[str]) -> None:
    if pf.num_row_groups == 0:
        return
    rg = pf.metadata.row_group(0)
    comps = {rg.column(i).compression.upper() for i in range(rg.num_columns)}
    if comps - {"ZSTD"}:
        errors.append(f"{name}: expected ZSTD compression, found {sorted(comps)}")


def check_range(table: pa.Table, col: str, lo: float | None, hi: float | None, name: str, errors: list[str]) -> None:
    if col not in table.column_names:
        return
    arr = table[col]
    valid = pc.drop_null(arr)
    if len(valid) == 0:
        return
    if pa.types.is_floating(valid.type):
        finite = pc.is_finite(valid)
        nonfinite = len(valid) - int(pc.sum(finite.cast(pa.int64())).as_py() or 0)
        if nonfinite:
            errors.append(f"{name}: column '{col}' has {nonfinite} non-finite value(s)")
            valid = pc.filter(valid, finite)
            if len(valid) == 0:
                return
    mm = pc.min_max(valid).as_py()
    if lo is not None and mm["min"] < lo:
        errors.append(f"{name}: column '{col}' min {mm['min']} < {lo}")
    if hi is not None and mm["max"] > hi:
        errors.append(f"{name}: column '{col}' max {mm['max']} > {hi}")


def verify(
    directory: Path,
    manifest_path: Path,
    *,
    strict_release: bool = False,
    expected_version: str | None = None,
    cadence_min: int | None = None,
    skip_dup_keys: bool = False,
    compare_manifest: Path | None = None,
) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []

    if not manifest_path.exists():
        return [f"manifest not found: {manifest_path}"], [], {}

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for key in REQUIRED_MANIFEST_KEYS:
        if key not in manifest or manifest[key] in (None, ""):
            errors.append(f"manifest missing required key: {key}")

    cat_ver = manifest.get("catalogue_version")
    if strict_release:
        if not cat_ver:
            errors.append("manifest missing required release key: catalogue_version")
        doi = str(manifest.get("zenodo_doi", ""))
        if not doi or "PENDING" in doi.upper() or "XXXX" in doi.upper():
            errors.append(f"manifest zenodo_doi is not finalised: {doi!r}")
        if manifest.get("is_demo"):
            errors.append("manifest has is_demo=true under --strict-release")

    if expected_version:
        if cat_ver != expected_version:
            errors.append(f"catalogue_version mismatch: manifest has {cat_ver!r}, expected {expected_version!r}")

    files = manifest.get("files", [])
    if not isinstance(files, list) or not files:
        errors.append("manifest 'files' must be a non-empty list")
        return errors, warnings, {}

    listed_names = set()
    total_bytes = 0
    spot_entries: list[dict] = []
    coverage_entry: dict | None = None

    for entry in files:
        for k in REQUIRED_FILE_KEYS:
            if k not in entry:
                errors.append(f"file entry missing key '{k}': {entry}")
                continue
        name = entry["name"]
        listed_names.add(name)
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

        if entry.get("role") == "spots":
            spot_entries.append(entry)
        elif entry.get("role") == "coverage":
            coverage_entry = entry

    # Check for stray unlisted .parquet files
    actual_parquets = {p.name for p in directory.glob("*.parquet")}
    stray = sorted(actual_parquets - listed_names)
    if stray:
        errors.append(f"unlisted parquet file(s) in {directory}: {stray}")

    # Check Zenodo limits (include manifest.json itself in file count)
    total_files = len(files) + 1
    if total_files > ZENODO_MAX_FILES:
        errors.append(f"file count {total_files} exceeds Zenodo {ZENODO_MAX_FILES}-file limit")
    if total_bytes > ZENODO_TOTAL_LIMIT_BYTES:
        errors.append(f"total size {total_bytes} bytes exceeds Zenodo 50 GB limit")

    # Verify spot shards: schema, compression, ordering, duplicates, physical bounds
    prev_end: datetime | None = None
    seen_keys: set[str] | None = None if skip_dup_keys else set()
    dup_count = 0
    total_spot_rows = 0

    for entry in spot_entries:
        name = entry["name"]
        fpath = directory / name
        if not fpath.exists():
            continue
        pf = pq.ParquetFile(fpath)
        if pf.metadata.num_rows != entry["rows"]:
            errors.append(f"{name}: row mismatch (actual={pf.metadata.num_rows}, manifest={entry['rows']})")
        total_spot_rows += pf.metadata.num_rows
        check_compressions(pf, name, errors)

        schema = pf.schema_arrow
        for col, expected_type in CORE_SPOT_TYPES.items():
            if col not in schema.names:
                errors.append(f"{name}: missing required column '{col}'")
            elif schema.field(col).type != expected_type:
                errors.append(f"{name}: column '{col}' type {schema.field(col).type} != {expected_type}")

        # Stream row groups to keep RAM bounded
        last_t = None
        for rg_idx in range(pf.num_row_groups):
            cols = [c for c in (*REQUIRED_SPOT_ID_COLS, "area_msh", "lat_deg", "lon_deg", "mu") if c in schema.names]
            table = pf.read_row_group(rg_idx, columns=cols)
            for req in REQUIRED_SPOT_ID_COLS:
                if req in table.column_names and table[req].null_count:
                    errors.append(f"{name} rg {rg_idx}: column '{req}' has {table[req].null_count} null(s)")
            if "time" in table.column_names and len(table) > 0:
                times = table["time"].to_pylist()
                if last_t is not None and times[0] < last_t:
                    errors.append(f"{name} rg {rg_idx}: time goes backwards across row group ({times[0]} < {last_t})")
                if prev_end is not None and rg_idx == 0 and times[0] < prev_end:
                    errors.append(f"{name}: starts before previous shard ended ({times[0]} < {prev_end})")
                for a, b in zip(times, times[1:]):
                    if b < a:
                        errors.append(f"{name} rg {rg_idx}: unsorted time ({b} < {a})")
                        break
                last_t = times[-1]
            if seen_keys is not None and "spot_key" in table.column_names:
                for k in table["spot_key"].to_pylist():
                    if k in seen_keys:
                        dup_count += 1
                    else:
                        seen_keys.add(k)
            check_range(table, "area_msh", 0.0, None, f"{name} rg {rg_idx}", errors)
            check_range(table, "lat_deg", -90.0, 90.0, f"{name} rg {rg_idx}", errors)
            check_range(table, "lon_deg", 0.0, 360.0, f"{name} rg {rg_idx}", errors)
            check_range(table, "mu", 0.0, 1.0, f"{name} rg {rg_idx}", errors)

        if last_t is not None:
            prev_end = last_t

    if dup_count:
        errors.append(f"duplicate spot_key count across spot shards: {dup_count}")

    # Verify coverage.parquet
    cov_rows = 0
    if coverage_entry and (directory / coverage_entry["name"]).exists():
        cname = coverage_entry["name"]
        cpf = pq.ParquetFile(directory / cname)
        cov_rows = cpf.metadata.num_rows
        if cov_rows != coverage_entry["rows"]:
            errors.append(f"{cname}: row mismatch (actual={cov_rows}, manifest={coverage_entry['rows']})")
        check_compressions(cpf, cname, errors)
        ctab = cpf.read()
        if "status" in ctab.column_names:
            statuses = ctab["status"].to_pylist()
            pending = sum(1 for s in statuses if s == "pending")
            if pending:
                msg = f"{cname}: {pending} 'pending' slot(s) remain"
                (errors if strict_release else warnings).append(msg)
        if strict_release and cadence_min:
            tcol = "requested_utc" if "requested_utc" in ctab.column_names else "slot" if "slot" in ctab.column_names else None
            if tcol is None:
                errors.append(f"{cname}: missing requested_utc/slot column for cadence check")
            else:
                raw_vals = [v for v in ctab[tcol].to_pylist() if v is not None]
                vals = sorted(parse_utc(v) if isinstance(v, str) else v for v in raw_vals)
                if vals:
                    step = timedelta(minutes=cadence_min)
                    gaps = sum(1 for a, b in zip(vals, vals[1:]) if (b - a) != step)
                    if gaps:
                        errors.append(f"{cname}: {gaps} cadence gap(s) != {cadence_min} min in {tcol}")
    elif strict_release:
        errors.append("missing coverage.parquet entry (role='coverage')")

    # Optional diff against previous manifest
    diff_summary: dict | None = None
    if compare_manifest:
        prev = json.loads(compare_manifest.read_text(encoding="utf-8"))
        prev_map = {f["name"]: f["sha256"] for f in prev.get("files", [])}
        curr_map = {f["name"]: f["sha256"] for f in files}
        diff_summary = {
            "unchanged": sorted(k for k in curr_map if prev_map.get(k) == curr_map[k]),
            "changed": sorted(k for k in curr_map if k in prev_map and prev_map[k] != curr_map[k]),
            "added": sorted(k for k in curr_map if k not in prev_map),
            "removed": sorted(k for k in prev_map if k not in curr_map),
        }

    stats = {
        "files": len(files),
        "total_bytes": total_bytes,
        "spot_shards": len(spot_entries),
        "spot_rows": total_spot_rows,
        "coverage_rows": cov_rows,
        "diff": diff_summary,
    }
    return errors, warnings, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify an SSC Parquet catalogue bundle against manifest.json.")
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
