#!/usr/bin/env python3
"""Merge completed SSC chunk outputs chronologically into publishable Zstd Parquet shards.

Works with stdlib + pyarrow. Optional drms/astropy imports are loaded only when
--jsoc-harps is requested for live JSOC auditing of missing_harp slots.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import enrich_regions  # noqa: E402
import verify_catalogue  # noqa: E402

DEFAULT_MODEL_SHA256 = "d4d03268110740b212e96a269be2632a65a12aa128439a03ada730e15ff53cd2"

COVERAGE_SCHEMA = pa.schema(
    [
        ("requested_utc", pa.string()),
        ("time_utc", pa.string()),
        ("status", pa.string()),
        ("stage", pa.string()),
        ("reason", pa.string()),
        ("flags", pa.string()),
        ("stale", pa.int64()),
        ("regions", pa.int64()),
        ("measurements", pa.int64()),
        ("device", pa.string()),
    ]
)

SPOT_SCHEMA = verify_catalogue.EXPECTED_SPOT_SCHEMA
REGIONS_SCHEMA = verify_catalogue.EXPECTED_REGIONS_SCHEMA
REGIONS_ENRICHED_SCHEMA = verify_catalogue.EXPECTED_REGIONS_ENRICHED_SCHEMA

_CHUNK_ID_RE = re.compile(r"chunk_(\d+)", re.IGNORECASE)


def _default_model_sha256() -> str:
    models_json = SCRIPT_DIR.parent.parent / "ssc" / "models.json"
    if models_json.is_file():
        try:
            data = json.loads(models_json.read_text(encoding="utf-8"))
            sha = data.get("models", {}).get("unet", {}).get("sha256")
            if isinstance(sha, str) and len(sha) == 64:
                return sha
        except (OSError, ValueError):
            pass
    return DEFAULT_MODEL_SHA256


def _parse_chunk_id(path: Path) -> int | None:
    m = _CHUNK_ID_RE.search(path.name)
    return int(m.group(1)) if m else None


def _parse_utc(value: Any) -> datetime:
    return verify_catalogue.parse_utc(value)


def _iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cast_table(table: pa.Table, schema: pa.Schema) -> pa.Table:
    """Reorder and cast a Parquet table to an exact Arrow schema.

    Columns typed as pa.null() (for example all-None stage, reason, device, or time_utc)
    are materialised with pa.nulls() of the target type so concatenations never fail.
    """
    n = len(table)
    arrays: list[pa.Array | pa.ChunkedArray] = []
    for field in schema:
        if field.name not in table.column_names:
            arrays.append(pa.nulls(n, type=field.type))
            continue
        col = table[field.name]
        if pa.types.is_null(col.type):
            arrays.append(pa.nulls(n, type=field.type))
        elif col.type != field.type:
            arrays.append(col.cast(field.type))
        else:
            arrays.append(col)
    return pa.Table.from_arrays(arrays, schema=schema)


def _resolve_chunk_dirs(
    chunks_dir: Path | None,
    chunk_dirs: list[Path] | None,
    start_chunk: int | None,
    end_chunk: int | None,
    *,
    allow_chunk_gaps: bool,
    ignore_done_flag: bool,
) -> list[tuple[int | None, Path]]:
    candidates: list[Path] = []
    if chunks_dir is not None:
        if not chunks_dir.is_dir():
            raise SystemExit(f"chunks-dir does not exist or is not a directory: {chunks_dir}")
        for child in sorted(chunks_dir.iterdir()):
            if child.is_dir() and _parse_chunk_id(child) is not None:
                candidates.append(child)
    if chunk_dirs:
        for d in chunk_dirs:
            if not d.is_dir():
                raise SystemExit(f"chunk dir does not exist or is not a directory: {d}")
            candidates.append(d)

    if not candidates:
        raise SystemExit("No chunk directories found. Supply --chunks-dir or --chunk-dirs.")

    seen_paths: set[Path] = set()
    tagged: list[tuple[int | None, Path]] = []
    for c in candidates:
        resolved = c.resolve()
        if resolved in seen_paths:
            continue
        seen_paths.add(resolved)
        cid = _parse_chunk_id(c)
        if start_chunk is not None and cid is not None and cid < start_chunk:
            continue
        if end_chunk is not None and cid is not None and cid > end_chunk:
            continue
        tagged.append((cid, c))

    if not tagged:
        raise SystemExit("No chunk directories remain after applying --start-chunk / --end-chunk filters.")

    def _sort_key(item: tuple[int | None, Path]) -> tuple[int, int, str]:
        cid, path = item
        return (0, cid, path.name) if cid is not None else (1, 0, path.name)

    tagged.sort(key=_sort_key)

    ids = [cid for cid, _ in tagged if cid is not None]
    if len(ids) != len(set(ids)):
        raise SystemExit(f"Duplicate chunk IDs detected: {ids}")

    if ids and not allow_chunk_gaps:
        expected = list(range(min(ids), max(ids) + 1))
        missing = sorted(set(expected) - set(ids))
        if missing:
            raise SystemExit(
                f"Chunk ID gap(s) detected: missing {missing}. Pass --allow-chunk-gaps to override."
            )

    if not ignore_done_flag:
        not_done: list[str] = []
        for _, cdir in tagged:
            out_dir = _chunk_out_dir(cdir)
            if not (out_dir / "DONE").is_file():
                not_done.append(cdir.name)
        if not_done:
            raise SystemExit(
                f"Chunk(s) missing DONE marker: {not_done}. Pass --ignore-done-flag to override."
            )

    return tagged


def _chunk_out_dir(chunk_dir: Path) -> Path:
    sub = chunk_dir / "out"
    return sub if sub.is_dir() else chunk_dir


def _find_spot_files(out_dir: Path) -> list[Path]:
    direct = out_dir / "catalog.parquet"
    if direct.is_file():
        return [direct]
    sharded = sorted(out_dir.glob("ssc_spots_*.parquet"))
    if sharded:
        return sharded
    return []


def _enrich_chunk_fallback(spot_files: list[Path], regions_path: Path | None) -> pa.Table:
    spot_rows: list[dict[str, Any]] = []
    mag_mean_by_feature: dict[str, float] = {}
    mag_rows_by_group: dict[tuple[datetime, int, int], list[dict[str, Any]]] = defaultdict(list)
    group_flags_by_key: dict[tuple[datetime, int, int], list[str | None]] = defaultdict(list)
    umbra_count_by_key: dict[tuple[datetime, int, int], int] = {}

    for spath in spot_files:
        pf = pq.ParquetFile(spath)
        for batch in pf.iter_batches():
            for row in batch.to_pylist():
                key = (_parse_utc(row["time"]), int(row["noaa"]), int(row["harpnum"]))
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
                    if fid and enrich_regions._is_finite(mv) and (not unit or unit in enrich_regions.VALID_MAG_UNITS):
                        mag_mean_by_feature[fid] = float(mv)

    quiet_regions: list[dict[str, Any]] = []
    if regions_path is not None and regions_path.is_file():
        rpf = pq.ParquetFile(regions_path)
        for batch in rpf.iter_batches():
            for row in batch.to_pylist():
                if int(row.get("spots") or 0) == 0:
                    quiet_regions.append(row)

    rows = enrich_regions.aggregate_region_rows(
        spot_rows=spot_rows,
        mag_mean_by_feature=mag_mean_by_feature,
        quiet_regions=quiet_regions,
        mag_rows_by_group=mag_rows_by_group,
        group_flags_by_key=group_flags_by_key,
        umbra_count_by_key=umbra_count_by_key,
    )
    return pa.Table.from_pylist(rows, schema=REGIONS_ENRICHED_SCHEMA)


def _parse_noaa_ars(raw: Any) -> list[int]:
    if raw is None:
        return []
    if isinstance(raw, int):
        return [raw] if raw > 0 else []
    text = str(raw).strip()
    if not text or text.upper() in {"MISSING", "NAN", "NONE"}:
        return []
    out: list[int] = []
    for tok in re.split(r"[,\s;]+", text):
        if not tok:
            continue
        try:
            val = int(float(tok))
            if val > 0 and val not in out:
                out.append(val)
        except ValueError:
            continue
    return out


def _normalize_harp_record(raw: dict[str, Any]) -> dict[str, Any]:
    quality = raw.get("quality")
    if quality is None and "QUALITY" in raw:
        quality = raw["QUALITY"]
    if quality is not None:
        try:
            quality = int(quality)
        except (TypeError, ValueError):
            quality = None

    harps_raw = raw.get("harps")
    harp_records: list[dict[str, Any]] = []
    if isinstance(harps_raw, list):
        for h in harps_raw:
            if not isinstance(h, dict):
                continue
            noaa_num = h.get("noaa_num", h.get("NOAA_NUM"))
            try:
                noaa_num_int = int(noaa_num) if noaa_num is not None else 0
            except (TypeError, ValueError):
                noaa_num_int = 0
            noaa_ars = _parse_noaa_ars(h.get("noaa_ars", h.get("NOAA_ARS")))
            harp_records.append(
                {
                    "harpnum": h.get("harpnum", h.get("HARPNUM")),
                    "noaa_num": noaa_num_int,
                    "noaa_ars": noaa_ars,
                }
            )
        harp_count = len(harp_records)
    elif isinstance(harps_raw, int):
        harp_count = harps_raw
    else:
        hc = raw.get("harp_count")
        harp_count = int(hc) if hc is not None else None

    multi_noaa = [
        h for h in harp_records if (h.get("noaa_num") or 0) > 1 or len(h.get("noaa_ars") or []) > 1
    ]
    return {
        "quality": quality,
        "harp_count": harp_count,
        "harps": harp_records,
        "multi_noaa_count": len(multi_noaa),
        "multi_noaa_harps": multi_noaa,
    }


def _query_jsoc_harps(slots: list[str]) -> dict[str, dict[str, Any]]:
    if importlib.util.find_spec("drms") is None:
        raise SystemExit("--jsoc-harps requires the optional 'drms' package to be installed.")
    import drms

    client = drms.Client()
    results: dict[str, dict[str, Any]] = {}
    for slot_iso in slots:
        dt = _parse_utc(slot_iso)
        t_tai = (dt + timedelta(seconds=37)).strftime("%Y.%m.%d_%H:%M:%S_TAI")
        quality: int | None = None
        try:
            mq = client.query(f"hmi.M_720s[{t_tai}]", key="QUALITY")
            if mq is not None and len(mq) > 0:
                val = mq["QUALITY"].iloc[0]
                if val is not None:
                    quality = int(val)
        except Exception as exc:  # pragma: no cover - network dependent
            print(f"WARN: hmi.M_720s query failed at {slot_iso}: {exc}", file=sys.stderr)

        harp_records: list[dict[str, Any]] = []
        harp_count: int | None = None
        try:
            hq = client.query(f"hmi.Mharp_720s[][{t_tai}]", key="HARPNUM,NOAA_NUM,NOAA_ARS")
            if hq is None or len(hq) == 0:
                harp_count = 0
            else:
                for _, row in hq.iterrows():
                    harp_records.append(
                        {
                            "harpnum": int(row["HARPNUM"]) if row.get("HARPNUM") is not None else None,
                            "noaa_num": int(row["NOAA_NUM"]) if row.get("NOAA_NUM") is not None else 0,
                            "noaa_ars": _parse_noaa_ars(row.get("NOAA_ARS")),
                        }
                    )
                harp_count = len(harp_records)
        except Exception as exc:  # pragma: no cover - network dependent
            print(f"WARN: hmi.Mharp_720s query failed at {slot_iso}: {exc}", file=sys.stderr)

        results[_iso_utc(dt)] = _normalize_harp_record(
            {"quality": quality, "harp_count": harp_count, "harps": harp_records}
        )
    return results


def _load_jsoc_harps_json(path: Path) -> dict[str, dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and isinstance(raw.get("slots"), dict):
        raw = raw["slots"]
    if not isinstance(raw, dict):
        raise SystemExit(f"Unsupported --jsoc-harps-json structure in {path}")
    out: dict[str, dict[str, Any]] = {}
    for k, v in raw.items():
        if not isinstance(v, dict):
            continue
        out[_iso_utc(_parse_utc(k))] = _normalize_harp_record(v)
    return out


def _audit_and_reclassify_coverage(
    coverage_table: pa.Table,
    *,
    jsoc_harps: bool,
    jsoc_harps_json: Path | None,
    reclassify_quiet: bool,
    audit_path: Path,
) -> pa.Table:
    rows = coverage_table.to_pylist()
    missing_slots = [
        _iso_utc(_parse_utc(r["requested_utc"]))
        for r in rows
        if r.get("status") == "missing_harp" and r.get("requested_utc")
    ]
    unique_missing = sorted(set(missing_slots))

    audit_data: dict[str, dict[str, Any]] = {}
    if jsoc_harps_json is not None:
        audit_data = _load_jsoc_harps_json(jsoc_harps_json)
    elif jsoc_harps and unique_missing:
        audit_data = _query_jsoc_harps(unique_missing)

    confirmed_quiet: list[str] = []
    with_harps: list[str] = []
    unconfirmed: list[str] = []
    multi_noaa_slots: dict[str, list[dict[str, Any]]] = {}
    per_slot: dict[str, dict[str, Any]] = {}

    for slot_iso in unique_missing:
        rec = audit_data.get(slot_iso)
        if rec is None:
            unconfirmed.append(slot_iso)
            per_slot[slot_iso] = {"status": "unaudited", "quality": None, "harp_count": None}
            continue
        per_slot[slot_iso] = rec
        if rec["multi_noaa_count"] > 0:
            multi_noaa_slots[slot_iso] = rec["multi_noaa_harps"]
        if rec["quality"] == 0 and rec["harp_count"] == 0:
            confirmed_quiet.append(slot_iso)
        elif rec["harp_count"] is not None and rec["harp_count"] > 0:
            with_harps.append(slot_iso)
        else:
            unconfirmed.append(slot_iso)

    reclassified = 0
    if reclassify_quiet and confirmed_quiet:
        quiet_set = set(confirmed_quiet)
        for r in rows:
            if r.get("status") == "missing_harp" and r.get("requested_utc"):
                slot_iso = _iso_utc(_parse_utc(r["requested_utc"]))
                if slot_iso in quiet_set:
                    r["status"] = "no_numbered_harp"
                    r["reason"] = "verified 0 HARPs on valid hmi.M_720s"
                    reclassified += 1

    # Also record multi-NOAA HARPs present in the audit JSON outside missing_harp slots.
    for slot_iso, rec in sorted(audit_data.items()):
        if rec["multi_noaa_count"] > 0 and slot_iso not in multi_noaa_slots:
            multi_noaa_slots[slot_iso] = rec["multi_noaa_harps"]

    report = {
        "generated_utc": _iso_utc(datetime.now(timezone.utc)),
        "source": str(jsoc_harps_json) if jsoc_harps_json is not None else "drms_live",
        "missing_harp_slots": len(unique_missing),
        "confirmed_quiet_slots": len(confirmed_quiet),
        "with_harps_slots": len(with_harps),
        "unconfirmed_slots": len(unconfirmed),
        "reclassified_to_no_numbered_harp": reclassified,
        "multi_noaa_slot_count": len(multi_noaa_slots),
        "multi_noaa_harps": multi_noaa_slots,
        "slots": per_slot,
    }
    audit_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    return pa.Table.from_pylist(rows, schema=COVERAGE_SCHEMA)


def _write_spot_shards(
    chunk_spot_files: list[tuple[str, list[Path]]],
    out_dir: Path,
    *,
    target_shard_bytes: int,
    row_group_size: int,
) -> list[Path]:
    shard_paths: list[Path] = []
    shard_idx = 0
    writer: pq.ParquetWriter | None = None
    current_path: Path | None = None
    current_rows = 0

    def _open_new_shard() -> None:
        nonlocal writer, current_path, current_rows, shard_idx
        if writer is not None:
            writer.close()
        current_path = out_dir / f"ssc_spots_{shard_idx:04d}.parquet"
        shard_idx += 1
        writer = pq.ParquetWriter(
            current_path,
            schema=SPOT_SCHEMA,
            compression="zstd",
            write_statistics=True,
        )
        shard_paths.append(current_path)
        current_rows = 0

    def _write_slice(tbl: pa.Table) -> None:
        nonlocal current_rows
        if len(tbl) == 0:
            return
        if writer is None:
            _open_new_shard()
        assert writer is not None
        writer.write_table(tbl, row_group_size=row_group_size)
        current_rows += len(tbl)

    for _, paths in chunk_spot_files:
        if not paths:
            continue
        tables = [cast_table(pq.read_table(p), SPOT_SCHEMA) for p in paths]
        non_empty = [t for t in tables if len(t) > 0]
        if not non_empty:
            continue
        chunk_tbl = pa.concat_tables(non_empty, promote_options="none")
        chunk_tbl = chunk_tbl.sort_by(
            [("time", "ascending"), ("feature_id", "ascending"), ("obs_type", "ascending")]
        )

        # Split only at exact time boundaries when rotating shards.
        if writer is None:
            _open_new_shard()

        times = chunk_tbl["time"].to_pylist()
        total = len(chunk_tbl)
        start = 0
        while start < total:
            assert current_path is not None
            if current_rows > 0 and current_path.exists() and current_path.stat().st_size >= target_shard_bytes:
                _open_new_shard()

            # Write up to row_group_size rows, extending to finish the trailing timestamp group.
            end = min(total, start + row_group_size)
            while end < total and times[end] == times[end - 1]:
                end += 1
            _write_slice(chunk_tbl.slice(start, end - start))
            start = end

    if writer is None:
        _open_new_shard()
    assert writer is not None
    writer.close()
    return shard_paths


DEFAULT_REGIONS_ROW_GROUP_SIZE = 10_000
DEFAULT_SPOTS_ROW_GROUP_SIZE = 50_000
DEFAULT_COVERAGE_ROW_GROUP_SIZE = 75_000


def merge_chunks(
    *,
    chunks_dir: Path | None = None,
    chunk_dirs: list[Path] | None = None,
    start_chunk: int | None = None,
    end_chunk: int | None = None,
    out_dir: Path,
    catalogue_version: str,
    dataset_label: str,
    zenodo_doi: str = "PENDING",
    ssc_version: str = "0.4.7",
    model_sha256: str | None = None,
    data_base_url: str = "./",
    cadence_min: int | None = 12,
    target_shard_mib: float = 950.0,
    row_group_size: int | None = None,
    regions_row_group_size: int = DEFAULT_REGIONS_ROW_GROUP_SIZE,
    spots_row_group_size: int = DEFAULT_SPOTS_ROW_GROUP_SIZE,
    coverage_row_group_size: int = DEFAULT_COVERAGE_ROW_GROUP_SIZE,
    allow_chunk_gaps: bool = False,
    ignore_done_flag: bool = False,
    strict_release: bool = False,
    skip_verify: bool = False,
    jsoc_harps: bool = False,
    jsoc_harps_json: Path | None = None,
    reclassify_confirmed_quiet_harps: bool = False,
) -> tuple[Path, list[str], list[str]]:
    tagged = _resolve_chunk_dirs(
        chunks_dir,
        chunk_dirs,
        start_chunk,
        end_chunk,
        allow_chunk_gaps=allow_chunk_gaps,
        ignore_done_flag=ignore_done_flag,
    )

    if row_group_size is not None:
        effective_regions_rg = effective_spots_rg = effective_coverage_rg = row_group_size
    else:
        effective_regions_rg = regions_row_group_size
        effective_spots_rg = spots_row_group_size
        effective_coverage_rg = coverage_row_group_size
    for label, size in (
        ("regions_row_group_size", effective_regions_rg),
        ("spots_row_group_size", effective_spots_rg),
        ("coverage_row_group_size", effective_coverage_rg),
    ):
        if size <= 0:
            raise ValueError(f"{label} must be a positive integer, got {size}")

    out_dir.mkdir(parents=True, exist_ok=True)
    target_shard_bytes = max(1, int(target_shard_mib * 1024 * 1024))
    resolved_model_sha = model_sha256 or _default_model_sha256()

    cov_tables: list[pa.Table] = []
    reg_tables: list[pa.Table] = []
    enr_tables: list[pa.Table] = []
    chunk_spot_files: list[tuple[str, list[Path]]] = []

    for _, cdir in tagged:
        odir = _chunk_out_dir(cdir)
        cov_path = odir / "coverage.parquet"
        if not cov_path.is_file():
            raise SystemExit(f"Missing coverage.parquet in {odir}")
        cov_tables.append(cast_table(pq.read_table(cov_path), COVERAGE_SCHEMA))

        reg_path = odir / "regions.parquet"
        if reg_path.is_file():
            reg_tables.append(cast_table(pq.read_table(reg_path), REGIONS_SCHEMA))

        spot_files = _find_spot_files(odir)
        chunk_spot_files.append((cdir.name, spot_files))

        enr_path = odir / "regions_enriched.parquet"
        if enr_path.is_file():
            enr_tables.append(cast_table(pq.read_table(enr_path), REGIONS_ENRICHED_SCHEMA))
        else:
            enr_tables.append(_enrich_chunk_fallback(spot_files, reg_path if reg_path.is_file() else None))

    # Merge and sort coverage.parquet
    cov_all = pa.concat_tables(cov_tables, promote_options="none")
    if len(cov_all) > 0:
        cov_rows = cov_all.to_pylist()
        cov_rows.sort(key=lambda r: _parse_utc(r["requested_utc"]) if r.get("requested_utc") else datetime.min.replace(tzinfo=timezone.utc))
        cov_all = pa.Table.from_pylist(cov_rows, schema=COVERAGE_SCHEMA)

    if jsoc_harps or jsoc_harps_json is not None:
        cov_all = _audit_and_reclassify_coverage(
            cov_all,
            jsoc_harps=jsoc_harps,
            jsoc_harps_json=jsoc_harps_json,
            reclassify_quiet=reclassify_confirmed_quiet_harps,
            audit_path=out_dir / "jsoc_harp_audit.json",
        )

    cov_out = out_dir / "coverage.parquet"
    pq.write_table(
        cov_all,
        cov_out,
        compression="zstd",
        row_group_size=effective_coverage_rg,
        write_statistics=True,
    )

    # Merge and sort regions.parquet
    reg_out = out_dir / "regions.parquet"
    if reg_tables:
        reg_all = pa.concat_tables(reg_tables, promote_options="none")
        if len(reg_all) > 0:
            reg_all = reg_all.sort_by([("time", "ascending"), ("noaa", "ascending"), ("harpnum", "ascending")])
    else:
        reg_all = pa.Table.from_arrays([pa.nulls(0, type=f.type) for f in REGIONS_SCHEMA], schema=REGIONS_SCHEMA)
    pq.write_table(
        reg_all,
        reg_out,
        compression="zstd",
        row_group_size=effective_regions_rg,
        write_statistics=True,
    )

    # Merge and sort regions_enriched.parquet
    enr_out = out_dir / "regions_enriched.parquet"
    if enr_tables:
        enr_all = pa.concat_tables(enr_tables, promote_options="none")
        if len(enr_all) > 0:
            enr_all = enr_all.sort_by([("time", "ascending"), ("noaa", "ascending"), ("harpnum", "ascending")])
    else:
        enr_all = pa.Table.from_arrays(
            [pa.nulls(0, type=f.type) for f in REGIONS_ENRICHED_SCHEMA], schema=REGIONS_ENRICHED_SCHEMA
        )
    pq.write_table(
        enr_all,
        enr_out,
        compression="zstd",
        row_group_size=effective_regions_rg,
        write_statistics=True,
    )

    # Stream spot shards chronologically, rotating only on timestamp boundaries
    shard_paths = _write_spot_shards(
        chunk_spot_files,
        out_dir,
        target_shard_bytes=target_shard_bytes,
        row_group_size=effective_spots_rg,
    )

    files = [
        enrich_regions.parquet_file_entry(enr_out, role="regions_enriched", time_col="time"),
        enrich_regions.parquet_file_entry(reg_out, role="regions", time_col="time"),
        enrich_regions.parquet_file_entry(cov_out, role="coverage", time_col="requested_utc"),
    ]
    for sp in shard_paths:
        files.append(enrich_regions.parquet_file_entry(sp, role="spots", time_col="time"))

    manifest = {
        "catalogue_version": catalogue_version,
        "schema_version": "2.5",
        "ssc_version": ssc_version,
        "model_sha256": resolved_model_sha,
        "zenodo_doi": zenodo_doi,
        "data_base_url": data_base_url,
        "helioviewer_check_closest_image": False,
        "is_demo": False,
        "dataset_label": dataset_label,
        "generated_utc": _iso_utc(datetime.now(timezone.utc)),
        "files": files,
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    errors: list[str] = []
    warnings: list[str] = []
    if not skip_verify:
        errors, warnings, _ = verify_catalogue.verify(
            out_dir,
            manifest_path,
            strict_release=strict_release,
            expected_version=catalogue_version,
            cadence_min=cadence_min,
        )
    return manifest_path, errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--chunks-dir", type=Path, help="Parent directory containing chunk_XXXX subdirectories.")
    src.add_argument("--chunk-dirs", nargs="+", type=Path, help="Explicit list of chunk directories to merge.")
    parser.add_argument("--start-chunk", type=int, default=None, help="Inclusive minimum chunk ID to include.")
    parser.add_argument("--end-chunk", type=int, default=None, help="Inclusive maximum chunk ID to include.")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory for merged release bundle.")
    parser.add_argument("--catalogue-version", required=True, help="Release version string (e.g. catalog-v1.0).")
    parser.add_argument("--dataset-label", required=True, help="Human-readable label for manifest.json.")
    parser.add_argument("--zenodo-doi", default="PENDING", help="Zenodo DOI or PENDING.")
    parser.add_argument("--ssc-version", default="0.4.7", help="SSC software version recorded in manifest.json.")
    parser.add_argument("--model-sha256", default=None, help="Model SHA-256 digest (defaults to ssc/models.json).")
    parser.add_argument("--data-base-url", default="./", help="Base URL written to manifest.json.")
    parser.add_argument("--cadence-min", type=int, default=12, help="Expected slot cadence in minutes.")
    parser.add_argument("--target-shard-mib", type=float, default=950.0, help="Target spot shard size in MiB.")
    parser.add_argument(
        "--row-group-size",
        type=int,
        default=None,
        help="Optional override setting the Parquet row group size for all tables.",
    )
    parser.add_argument(
        "--regions-row-group-size",
        type=int,
        default=DEFAULT_REGIONS_ROW_GROUP_SIZE,
        help="Parquet row group size for regions.parquet and regions_enriched.parquet.",
    )
    parser.add_argument(
        "--spots-row-group-size",
        type=int,
        default=DEFAULT_SPOTS_ROW_GROUP_SIZE,
        help="Parquet row group size for ssc_spots_XXXX.parquet shards.",
    )
    parser.add_argument(
        "--coverage-row-group-size",
        type=int,
        default=DEFAULT_COVERAGE_ROW_GROUP_SIZE,
        help="Parquet row group size for coverage.parquet.",
    )
    parser.add_argument("--allow-chunk-gaps", action="store_true", help="Allow missing chunk IDs in range.")
    parser.add_argument("--ignore-done-flag", action="store_true", help="Do not require out/DONE marker files.")
    parser.add_argument("--strict-release", action="store_true", help="Run verify_catalogue with --strict-release.")
    parser.add_argument("--skip-verify", action="store_true", help="Skip post-merge verify_catalogue run.")
    parser.add_argument("--jsoc-harps", action="store_true", help="Audit missing_harp slots live against JSOC.")
    parser.add_argument("--jsoc-harps-json", type=Path, default=None, help="Offline JSON file for missing_harp audit.")
    parser.add_argument(
        "--reclassify-confirmed-quiet-harps",
        action="store_true",
        help="Reclassify missing_harp slots with valid hmi.M_720s QUALITY==0 and 0 HARPs to no_numbered_harp.",
    )
    args = parser.parse_args()

    manifest_path, errors, warnings = merge_chunks(
        chunks_dir=args.chunks_dir,
        chunk_dirs=args.chunk_dirs,
        start_chunk=args.start_chunk,
        end_chunk=args.end_chunk,
        out_dir=args.out_dir,
        catalogue_version=args.catalogue_version,
        dataset_label=args.dataset_label,
        zenodo_doi=args.zenodo_doi,
        ssc_version=args.ssc_version,
        model_sha256=args.model_sha256,
        data_base_url=args.data_base_url,
        cadence_min=args.cadence_min,
        target_shard_mib=args.target_shard_mib,
        row_group_size=args.row_group_size,
        regions_row_group_size=args.regions_row_group_size,
        spots_row_group_size=args.spots_row_group_size,
        coverage_row_group_size=args.coverage_row_group_size,
        allow_chunk_gaps=args.allow_chunk_gaps,
        ignore_done_flag=args.ignore_done_flag,
        strict_release=args.strict_release,
        skip_verify=args.skip_verify,
        jsoc_harps=args.jsoc_harps,
        jsoc_harps_json=args.jsoc_harps_json,
        reclassify_confirmed_quiet_harps=args.reclassify_confirmed_quiet_harps,
    )

    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    if errors:
        print(f"FAILED ({len(errors)} error(s))")
        return 1
    print(f"Merged catalogue OK: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
