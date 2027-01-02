"""Regression tests for SSC Explorer release tooling (Stage 1).

Covers enrich_regions.py, verify_catalogue.py, merge_chunks.py, and serve_range.py
without modifying core ssc/ or tests/.
"""

from __future__ import annotations

import http.client
import json
import math
import shutil
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
EXPLORER_DIR = REPO_ROOT / "explorer"
SCRIPTS_DIR = EXPLORER_DIR / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import merge_chunks  # noqa: E402
import serve_range  # noqa: E402
import verify_catalogue  # noqa: E402


def _build_synthetic_bundle(dest: Path, *, version: str = "catalog-v0.2") -> Path:
    chunks_root = dest / "_chunks"
    times = [
        datetime(2010, 5, 11, 0, 0, 0, tzinfo=timezone.utc) + timedelta(minutes=12 * i)
        for i in range(12)
    ]
    cov_rows = []
    reg_rows = []
    spot_rows = []
    for i, ts in enumerate(times):
        req_iso = ts.strftime("%Y-%m-%dT%H:%M:%SZ")
        if i == 0:
            cov_rows.append({
                "requested_utc": req_iso,
                "time_utc": req_iso,
                "status": "detections",
                "stage": "done",
                "reason": "ok",
                "flags": "ok",
                "stale": 0,
                "regions": 1,
                "measurements": 2,
                "device": "cpu",
            })
            reg_rows.append({
                "time": ts,
                "noaa": 11072,
                "harpnum": 14,
                "spots": 1,
                "umbrae": 0,
                "area_msh": 50.0,
                "positive_flux_mx": 1e20,
                "negative_flux_mx": 0.0,
                "signed_flux_mx": 1e20,
                "unsigned_flux_mx": 1e20,
                "quality_flags": "ok",
            })
            spot_rows.append(_minimal_spot_row(
                time=ts, feature_id="fid_1", obs_type="continuum", feature="whole_spot",
                noaa=11072, harpnum=14, area_msh=50.0,
            ))
            spot_rows.append(_minimal_spot_row(
                time=ts, feature_id="fid_1", obs_type="magnetogram", feature="whole_spot",
                noaa=11072, harpnum=14, area_msh=50.0, flux=1e20,
            ))
        else:
            cov_rows.append({
                "requested_utc": req_iso,
                "time_utc": None,
                "status": "no_numbered_harp",
                "stage": None,
                "reason": None,
                "flags": None,
                "stale": 0,
                "regions": 0,
                "measurements": 0,
                "device": None,
            })
    _make_synthetic_chunk(
        chunks_root / "chunk_0001",
        cov_rows=cov_rows,
        reg_rows=reg_rows,
        spot_rows=spot_rows,
    )
    bundle_dir = dest / "bundle"
    _, errors, warnings = merge_chunks.merge_chunks(
        chunks_dir=chunks_root,
        out_dir=bundle_dir,
        catalogue_version=version,
        dataset_label="Synthetic regression bundle",
        cadence_min=12,
    )
    assert errors == []
    assert warnings == []
    return bundle_dir


def _refresh_manifest_file(manifest_path: Path, filename: str) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    fpath = manifest_path.parent / filename
    pf = pq.ParquetFile(fpath)
    for entry in manifest["files"]:
        if entry["name"] == filename:
            entry["bytes"] = fpath.stat().st_size
            entry["sha256"] = verify_catalogue.sha256_file(fpath)
            entry["rows"] = pf.metadata.num_rows
            entry["row_groups"] = pf.metadata.num_row_groups
            break
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def test_enrich_regions_exact_parity_synthetic(tmp_path: Path) -> None:
    bundle = _build_synthetic_bundle(tmp_path / "src", version="catalog-v0.2")
    out_dir = tmp_path / "enriched"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in ("regions.parquet", "coverage.parquet", "ssc_spots_0000.parquet"):
        shutil.copy2(bundle / name, out_dir / name)

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "enrich_regions.py"),
            "--catalog",
            str(out_dir / "ssc_spots_0000.parquet"),
            "--regions",
            str(out_dir / "regions.parquet"),
            "--coverage",
            str(out_dir / "coverage.parquet"),
            "--out-dir",
            str(out_dir),
            "--catalogue-version",
            "catalog-v0.2",
            "--dataset-label",
            "Parity test",
            "--ssc-version",
            "0.4.6",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Wrote" in proc.stdout

    expected = pq.read_table(bundle / "regions_enriched.parquet")
    actual = pq.read_table(out_dir / "regions_enriched.parquet")
    assert actual.schema == expected.schema
    assert len(actual) == len(expected)

    exp_rows = expected.to_pylist()
    act_rows = actual.to_pylist()
    for i, (er, ar) in enumerate(zip(exp_rows, act_rows, strict=True)):
        for col in expected.column_names:
            ev, av = er[col], ar[col]
            if isinstance(ev, float) and isinstance(av, float):
                assert math.isclose(ev, av, rel_tol=1e-12, abs_tol=1e-15), f"row {i} {col}: {av} != {ev}"
            else:
                assert av == ev, f"row {i} {col}: {av!r} != {ev!r}"

    errors, warnings, _ = verify_catalogue.verify(
        out_dir,
        out_dir / "manifest.json",
        expected_version="catalog-v0.2",
        cadence_min=12,
    )
    assert errors == []
    assert warnings == []


def test_verify_catalogue_positive_bundle(tmp_path: Path) -> None:
    bundle = _build_synthetic_bundle(tmp_path / "src", version="catalog-v0.2")
    errors, warnings, stats = verify_catalogue.verify(
        bundle,
        bundle / "manifest.json",
        expected_version="catalog-v0.2",
        cadence_min=12,
    )
    assert errors == []
    assert warnings == []
    assert stats["spot_rows"] == 2
    assert stats["coverage_rows"] == 12


def test_verify_fault_nulled_active_flux(tmp_path: Path) -> None:
    bundle = _build_synthetic_bundle(tmp_path / "b", version="catalog-v0.2")
    fpath = bundle / "regions_enriched.parquet"
    rows = pq.read_table(fpath).to_pylist()
    for r in rows:
        if r["spots"] > 0 and r["unsigned_flux_mx"] is not None:
            r["unsigned_flux_mx"] = None
            break
    pq.write_table(
        pa.Table.from_pylist(rows, schema=verify_catalogue.EXPECTED_REGIONS_ENRICHED_SCHEMA),
        fpath,
        compression="zstd",
    )
    _refresh_manifest_file(bundle / "manifest.json", "regions_enriched.parquet")
    errors, _, _ = verify_catalogue.verify(bundle, bundle / "manifest.json", expected_version="catalog-v0.2")
    assert any("cross-table mismatch between regions and regions_enriched" in e for e in errors)


def test_verify_fault_unsorted_coverage(tmp_path: Path) -> None:
    bundle = _build_synthetic_bundle(tmp_path / "b", version="catalog-v0.2")
    fpath = bundle / "coverage.parquet"
    table = pq.read_table(fpath)
    rows = table.to_pylist()
    rows[5], rows[6] = rows[6], rows[5]
    pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), fpath, compression="zstd")
    _refresh_manifest_file(bundle / "manifest.json", "coverage.parquet")
    errors, _, _ = verify_catalogue.verify(bundle, bundle / "manifest.json", expected_version="catalog-v0.2")
    assert any("out-of-order timestamp" in e for e in errors)


def test_verify_fault_duplicate_coverage_without_cadence(tmp_path: Path) -> None:
    bundle = _build_synthetic_bundle(tmp_path / "b", version="catalog-v0.2")
    fpath = bundle / "coverage.parquet"
    table = pq.read_table(fpath)
    rows = table.to_pylist()
    rows[5] = dict(rows[4])
    pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), fpath, compression="zstd")
    _refresh_manifest_file(bundle / "manifest.json", "coverage.parquet")
    errors, _, _ = verify_catalogue.verify(bundle, bundle / "manifest.json", cadence_min=None)
    assert any("duplicate timestamp" in e for e in errors)


def test_verify_fault_snappy_in_second_row_group(tmp_path: Path) -> None:
    bundle = _build_synthetic_bundle(tmp_path / "b", version="catalog-v0.2")
    fpath = bundle / "ssc_spots_0000.parquet"
    table = pq.read_table(fpath)
    mid = len(table) // 2
    t0, t1 = table.slice(0, mid), table.slice(mid)
    # Use ZSTD in row group 0 and Snappy in row group 1 via per-rg write into separate files
    # isn't directly exposed by ParquetWriter, so write Snappy across the whole table with 2 row groups
    # and verify rg 1 is flagged explicitly.
    pq.write_table(
        pa.concat_tables([t0, t1]),
        fpath,
        compression="snappy",
        row_group_size=mid,
    )
    _refresh_manifest_file(bundle / "manifest.json", "ssc_spots_0000.parquet")
    errors, _, _ = verify_catalogue.verify(bundle, bundle / "manifest.json")
    assert any("rg 1: expected ZSTD compression" in e for e in errors)


def test_verify_fault_nan_in_circularity(tmp_path: Path) -> None:
    bundle = _build_synthetic_bundle(tmp_path / "b", version="catalog-v0.2")
    fpath = bundle / "ssc_spots_0000.parquet"
    table = pq.read_table(fpath)
    rows = table.to_pylist()
    rows[0]["circularity"] = float("nan")
    pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), fpath, compression="zstd")
    _refresh_manifest_file(bundle / "manifest.json", "ssc_spots_0000.parquet")
    errors, _, _ = verify_catalogue.verify(bundle, bundle / "manifest.json")
    assert any("circularity" in e and "non-finite" in e for e in errors)


def test_verify_fault_malformed_manifest_entry_missing_name(tmp_path: Path) -> None:
    bundle = _build_synthetic_bundle(tmp_path / "b", version="catalog-v0.2")
    manifest_path = bundle / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"].append({"role": "spots", "rows": 0, "bytes": 0, "sha256": "deadbeef"})
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    errors, _, _ = verify_catalogue.verify(bundle, manifest_path)
    assert any("missing key(s)" in e and "name" in e for e in errors)


def _make_synthetic_chunk(
    chunk_dir: Path,
    *,
    cov_rows: list[dict],
    reg_rows: list[dict],
    spot_rows: list[dict],
    cov_compression: str = "zstd",
    null_typed_cov_cols: bool = False,
) -> Path:
    out_dir = chunk_dir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    if null_typed_cov_cols:
        cov_table = pa.Table.from_pylist(cov_rows)
    else:
        cov_table = pa.Table.from_pylist(cov_rows, schema=merge_chunks.COVERAGE_SCHEMA)
    pq.write_table(cov_table, out_dir / "coverage.parquet", compression=cov_compression)
    pq.write_table(
        pa.Table.from_pylist(reg_rows, schema=merge_chunks.REGIONS_SCHEMA),
        out_dir / "regions.parquet",
        compression="zstd",
    )
    pq.write_table(
        pa.Table.from_pylist(spot_rows, schema=merge_chunks.SPOT_SCHEMA),
        out_dir / "catalog.parquet",
        compression="zstd",
    )
    (out_dir / "DONE").write_text("{}\n", encoding="utf-8")
    return chunk_dir


def _minimal_spot_row(
    *,
    time: datetime,
    feature_id: str,
    obs_type: str,
    feature: str,
    noaa: int,
    harpnum: int,
    area_msh: float,
    flux: float | None = None,
) -> dict:
    row = {field.name: None for field in merge_chunks.SPOT_SCHEMA}
    row.update(
        {
            "spot_key": f"{feature_id}|{obs_type}|{'intensity' if obs_type == 'continuum' else 'b_los'}",
            "feature_id": feature_id,
            "time": time,
            "noaa": noaa,
            "harpnum": harpnum,
            "obs_type": obs_type,
            "quantity": "intensity" if obs_type == "continuum" else "b_los",
            "unit": "DN/s" if obs_type == "continuum" else "G",
            "n_pixels": 100,
            "n_valid": 100,
            "valid_fraction": 1.0,
            "feature": feature,
            "spot_id": 1,
            "parent_spot_id": 1,
            "x_arcsec": 100.0,
            "y_arcsec": -50.0,
            "r_arcsec": math.hypot(100.0, -50.0),
            "theta_deg": 0.0,
            "lat_deg": -5.0,
            "lon_deg": 120.0,
            "lcm_deg": 10.0,
            "area_deg2": 0.1,
            "area_msh": area_msh,
            "area_km2": area_msh * 3.043,
            "mean": 0.5 if obs_type == "continuum" else 500.0,
            "mu": 0.95,
            "umbra_count": 0,
            "has_umbra": 0,
            "touches_boundary": 0,
            "quality_flags": "ok",
            "intensity_contrast": 0.2 if obs_type == "continuum" else None,
            "positive_flux_mx": flux if obs_type == "magnetogram" else None,
            "negative_flux_mx": 0.0 if obs_type == "magnetogram" else None,
            "signed_flux_mx": flux if obs_type == "magnetogram" else None,
            "unsigned_flux_mx": flux if obs_type == "magnetogram" else None,
        }
    )
    return row


def test_merge_chunks_mixed_null_types_snappy_and_unsorted_spots(tmp_path: Path) -> None:
    chunks_root = tmp_path / "chunks"
    t1 = datetime(2010, 5, 11, 0, 0, 0, tzinfo=timezone.utc)
    t2 = datetime(2010, 5, 11, 0, 12, 0, tzinfo=timezone.utc)
    t3 = datetime(2010, 5, 11, 0, 24, 0, tzinfo=timezone.utc)

    # Chunk 1 has all-None stage/reason/device/time_utc (pa.null() columns) and Snappy coverage
    _make_synthetic_chunk(
        chunks_root / "chunk_0001",
        cov_rows=[
            {
                "requested_utc": "2010-05-11T00:00:00Z",
                "time_utc": None,
                "status": "missing_harp",
                "stage": None,
                "reason": None,
                "flags": None,
                "stale": 0,
                "regions": 0,
                "measurements": 0,
                "device": None,
            },
            {
                "requested_utc": "2010-05-11T00:12:00Z",
                "time_utc": None,
                "status": "no_numbered_harp",
                "stage": None,
                "reason": None,
                "flags": None,
                "stale": 0,
                "regions": 0,
                "measurements": 0,
                "device": None,
            },
        ],
        reg_rows=[],
        spot_rows=[],
        cov_compression="snappy",
        null_typed_cov_cols=True,
    )

    # Chunk 2 has string stage/reason/device and unsorted spot rows
    _make_synthetic_chunk(
        chunks_root / "chunk_0002",
        cov_rows=[
            {
                "requested_utc": "2010-05-11T00:24:00Z",
                "time_utc": "2010-05-11T00:24:00Z",
                "status": "detections",
                "stage": "done",
                "reason": "ok",
                "flags": "ok",
                "stale": 0,
                "regions": 1,
                "measurements": 2,
                "device": "cpu",
            }
        ],
        reg_rows=[
            {
                "time": t3,
                "noaa": 11072,
                "harpnum": 14,
                "spots": 1,
                "umbrae": 0,
                "area_msh": 50.0,
                "positive_flux_mx": 1e20,
                "negative_flux_mx": 0.0,
                "signed_flux_mx": 1e20,
                "unsigned_flux_mx": 1e20,
                "quality_flags": "ok",
            }
        ],
        spot_rows=[
            _minimal_spot_row(
                time=t3, feature_id="fid_1", obs_type="magnetogram", feature="whole_spot", noaa=11072, harpnum=14, area_msh=50.0, flux=1e20
            ),
            _minimal_spot_row(
                time=t3, feature_id="fid_1", obs_type="continuum", feature="whole_spot", noaa=11072, harpnum=14, area_msh=50.0
            ),
        ],
    )
    assert t1 < t2 < t3

    out_dir = tmp_path / "merged"
    manifest_path, errors, warnings = merge_chunks.merge_chunks(
        chunks_dir=chunks_root,
        out_dir=out_dir,
        catalogue_version="catalog-v0.2",
        dataset_label="Synthetic merge test",
        cadence_min=12,
    )
    assert errors == []
    assert warnings == []
    assert manifest_path.is_file()

    # Confirm coverage was re-compressed to ZSTD and spots were sorted (continuum before magnetogram)
    cov_pf = pq.ParquetFile(out_dir / "coverage.parquet")
    assert cov_pf.metadata.row_group(0).column(0).compression.upper() == "ZSTD"
    spots = pq.read_table(out_dir / "ssc_spots_0000.parquet").to_pylist()
    assert [r["obs_type"] for r in spots] == ["continuum", "magnetogram"]


def test_merge_chunks_rejects_chunk_gap(tmp_path: Path) -> None:
    chunks_root = tmp_path / "chunks"
    for cid, ts in ((1, "2010-05-11T00:00:00Z"), (3, "2010-05-11T00:12:00Z")):
        _make_synthetic_chunk(
            chunks_root / f"chunk_{cid:04d}",
            cov_rows=[
                {
                    "requested_utc": ts,
                    "time_utc": None,
                    "status": "no_numbered_harp",
                    "stage": None,
                    "reason": None,
                    "flags": None,
                    "stale": 0,
                    "regions": 0,
                    "measurements": 0,
                    "device": None,
                }
            ],
            reg_rows=[],
            spot_rows=[],
        )
    with pytest.raises(SystemExit, match="Chunk ID gap"):
        merge_chunks.merge_chunks(
            chunks_dir=chunks_root,
            out_dir=tmp_path / "merged",
            catalogue_version="catalog-v0.2",
            dataset_label="Gap test",
        )


def test_merge_chunks_jsoc_harp_audit_and_reclassify(tmp_path: Path) -> None:
    chunks_root = tmp_path / "chunks"
    _make_synthetic_chunk(
        chunks_root / "chunk_0001",
        cov_rows=[
            {
                "requested_utc": "2010-05-11T00:00:00Z",
                "time_utc": None,
                "status": "missing_harp",
                "stage": None,
                "reason": "no HARP files",
                "flags": None,
                "stale": 0,
                "regions": 0,
                "measurements": 0,
                "device": None,
            },
            {
                "requested_utc": "2010-05-11T00:12:00Z",
                "time_utc": None,
                "status": "missing_harp",
                "stage": None,
                "reason": "no HARP files",
                "flags": None,
                "stale": 0,
                "regions": 0,
                "measurements": 0,
                "device": None,
            },
        ],
        reg_rows=[],
        spot_rows=[],
    )
    audit_json = tmp_path / "jsoc_harps.json"
    audit_json.write_text(
        json.dumps(
            {
                "2010-05-11T00:00:00Z": {"quality": 0, "harps": []},
                "2010-05-11T00:12:00Z": {
                    "quality": 0,
                    "harps": [{"HARPNUM": 24, "NOAA_NUM": 2, "NOAA_ARS": "11072,11073"}],
                },
            }
        ),
        encoding="utf-8",
    )

    out_dir = tmp_path / "merged"
    _, errors, _ = merge_chunks.merge_chunks(
        chunks_dir=chunks_root,
        out_dir=out_dir,
        catalogue_version="catalog-v0.2",
        dataset_label="Audit test",
        jsoc_harps_json=audit_json,
        reclassify_confirmed_quiet_harps=True,
    )
    assert errors == []

    cov = {r["requested_utc"]: r for r in pq.read_table(out_dir / "coverage.parquet").to_pylist()}
    assert cov["2010-05-11T00:00:00Z"]["status"] == "no_numbered_harp"
    assert cov["2010-05-11T00:00:00Z"]["reason"] == "verified 0 HARPs on valid hmi.M_720s"
    assert cov["2010-05-11T00:12:00Z"]["status"] == "missing_harp"

    report = json.loads((out_dir / "jsoc_harp_audit.json").read_text(encoding="utf-8"))
    assert report["confirmed_quiet_slots"] == 1
    assert report["with_harps_slots"] == 1
    assert report["reclassified_to_no_numbered_harp"] == 1
    assert report["multi_noaa_slot_count"] == 1
    assert "2010-05-11T00:12:00Z" in report["multi_noaa_harps"]


def test_serve_range_keepalive_head_range_then_get_and_416(tmp_path: Path) -> None:
    payload = b"0123456789abcdefghijklmnopqrstuvwxyz"
    (tmp_path / "sample.bin").write_bytes(payload)

    handler = partial(serve_range.RangeCorsHandler, directory=str(tmp_path))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        # 1. HEAD with Range header on HTTP/1.1 keep-alive connection
        conn.request("HEAD", "/sample.bin", headers={"Range": "bytes=0-9"})
        r1 = conn.getresponse()
        assert r1.status == 206
        assert r1.getheader("Content-Range") == f"bytes 0-9/{len(payload)}"
        assert r1.getheader("Content-Length") == "10"
        assert r1.read() == b""

        # 2. Subsequent GET without Range on the SAME keep-alive socket must return full body
        conn.request("GET", "/sample.bin")
        r2 = conn.getresponse()
        assert r2.status == 200
        body2 = r2.read()
        assert body2 == payload

        # 3. GET with valid Range returns 206
        conn.request("GET", "/sample.bin", headers={"Range": "bytes=10-15"})
        r3 = conn.getresponse()
        assert r3.status == 206
        assert r3.getheader("Content-Range") == f"bytes 10-15/{len(payload)}"
        assert r3.read() == payload[10:16]

        # 4. Out-of-bounds / bytes=-0 returns 416 with Content-Range
        conn.request("GET", "/sample.bin", headers={"Range": "bytes=-0"})
        r4 = conn.getresponse()
        assert r4.status == 416
        assert r4.getheader("Content-Range") == f"bytes */{len(payload)}"
        assert r4.read() == b""

        conn.close()
    finally:
        server.shutdown()
        server.server_close()


def test_merge_chunks_per_table_row_groups(tmp_path: Path) -> None:
    assert merge_chunks.DEFAULT_REGIONS_ROW_GROUP_SIZE == 10_000
    assert merge_chunks.DEFAULT_SPOTS_ROW_GROUP_SIZE == 50_000
    assert merge_chunks.DEFAULT_COVERAGE_ROW_GROUP_SIZE == 75_000

    chunks_root = tmp_path / "chunks"
    times = [
        datetime(2010, 5, 11, 0, 0, 0, tzinfo=timezone.utc) + timedelta(minutes=12 * i)
        for i in range(12)
    ]
    cov_rows = []
    reg_rows = []
    spot_rows = []
    for i, ts in enumerate(times):
        req_iso = ts.strftime("%Y-%m-%dT%H:%M:%SZ")
        cov_rows.append({
            "requested_utc": req_iso,
            "time_utc": req_iso,
            "status": "detections",
            "stage": "done",
            "reason": "ok",
            "flags": "ok",
            "stale": 0,
            "regions": 1,
            "measurements": 2,
            "device": "cpu",
        })
        reg_rows.append({
            "time": ts,
            "noaa": 11072,
            "harpnum": 14,
            "spots": 1,
            "umbrae": 0,
            "area_msh": 50.0,
            "positive_flux_mx": 1e20,
            "negative_flux_mx": 0.0,
            "signed_flux_mx": 1e20,
            "unsigned_flux_mx": 1e20,
            "quality_flags": "ok",
        })
        spot_rows.append(_minimal_spot_row(
            time=ts, feature_id=f"fid_{i}", obs_type="continuum", feature="whole_spot",
            noaa=11072, harpnum=14, area_msh=50.0,
        ))
        spot_rows.append(_minimal_spot_row(
            time=ts, feature_id=f"fid_{i}", obs_type="magnetogram", feature="whole_spot",
            noaa=11072, harpnum=14, area_msh=50.0, flux=1e20,
        ))
    _make_synthetic_chunk(
        chunks_root / "chunk_0001",
        cov_rows=cov_rows,
        reg_rows=reg_rows,
        spot_rows=spot_rows,
    )

    out_per_table = tmp_path / "per_table"
    _, errors, warnings = merge_chunks.merge_chunks(
        chunks_dir=chunks_root,
        out_dir=out_per_table,
        catalogue_version="catalog-v0.3",
        dataset_label="Row group test",
        cadence_min=12,
        regions_row_group_size=3,
        spots_row_group_size=8,
        coverage_row_group_size=6,
    )
    assert errors == []
    assert warnings == []
    assert pq.ParquetFile(out_per_table / "regions.parquet").metadata.num_row_groups == 4
    assert pq.ParquetFile(out_per_table / "regions_enriched.parquet").metadata.num_row_groups == 4
    assert pq.ParquetFile(out_per_table / "coverage.parquet").metadata.num_row_groups == 2
    assert pq.ParquetFile(out_per_table / "ssc_spots_0000.parquet").metadata.num_row_groups == 3

    out_override = tmp_path / "override"
    _, errors, warnings = merge_chunks.merge_chunks(
        chunks_dir=chunks_root,
        out_dir=out_override,
        catalogue_version="catalog-v0.3",
        dataset_label="Row group override test",
        cadence_min=12,
        row_group_size=4,
    )
    assert errors == []
    assert warnings == []
    assert pq.ParquetFile(out_override / "regions.parquet").metadata.num_row_groups == 3
    assert pq.ParquetFile(out_override / "regions_enriched.parquet").metadata.num_row_groups == 3
    assert pq.ParquetFile(out_override / "coverage.parquet").metadata.num_row_groups == 3
    assert pq.ParquetFile(out_override / "ssc_spots_0000.parquet").metadata.num_row_groups == 6

    with pytest.raises(ValueError, match="positive integer"):
        merge_chunks.merge_chunks(
            chunks_dir=chunks_root,
            out_dir=tmp_path / "bad",
            catalogue_version="catalog-v0.3",
            dataset_label="Bad row group",
            regions_row_group_size=0,
        )

