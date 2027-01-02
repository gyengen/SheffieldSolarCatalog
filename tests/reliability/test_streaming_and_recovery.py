"""Exercise the real store, headers, WCS, preprocessing and export code offline."""

import io
import json
import shutil
import sqlite3
import sys
import tarfile
import urllib.error
from datetime import timedelta
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from astropy.io import fits

import ssc
from ssc import fetch, pipeline
from ssc.cli import main, resume
from ssc.example import START, _fixture, _predict
from ssc.observation import find_local_files
from ssc.progress import Progress
from ssc.streaming import run_streaming


def local(tmp_path, n=1, **kwargs):
    p = ssc.plan(
        START,
        START + timedelta(hours=n),
        local=True,
        data_dir=tmp_path / "data",
        out_dir=tmp_path / "out",
        formats=kwargs.pop("formats", ("csv", "sqlite")),
        **kwargs,
    )
    return run_streaming(**p._options, _predictor=_predict)


@pytest.mark.parametrize(
    "opts",
    [
        dict(cadence=False),
        dict(cadence=1.5),
        dict(cadence=0),
        dict(poll_seconds=float("nan")),
        dict(max_wait_polls=0),
        dict(harp_tolerance_minutes=-1),
        dict(formats=("jpeg",)),
        dict(style=ssc.PlotStyle(png_dpi=0)),
        dict(device="gpu"),
        dict(resume="true"),
        dict(export_method="ftp"),
        dict(batch_size=0),
        dict(batch_size=False),
        dict(batch_size=1.5),
    ],
    ids=[
        "boolean_cadence",
        "fractional_cadence",
        "zero_cadence",
        "nan_poll_interval",
        "zero_wait_polls",
        "negative_harp_tolerance",
        "unsupported_jpeg",
        "zero_png_dpi",
        "invalid_device_gpu",
        "string_resume_flag",
        "invalid_export_method",
        "zero_batch_size",
        "boolean_batch_size",
        "fractional_batch_size",
    ],
)
def test_bad_options(opts):
    with pytest.raises((ValueError, TypeError)):
        ssc.plan(START, **opts)
    with pytest.raises((ValueError, TypeError)):
        ssc.run(START, **opts)


def test_plan(tmp_path, monkeypatch):
    monkeypatch.setenv("SSC_UNET_CHECKPOINT", str(tmp_path / "missing"))
    monkeypatch.setenv("SSC_UNET_MODEL_URL", "https://example.com/REPLACE_WITH?secret")
    monkeypatch.setenv("JSOC_EMAIL", "secret@example.com")
    p = ssc.plan(
        START, START + timedelta(days=1), data_dir=tmp_path / "raw", out_dir=tmp_path / "result"
    )
    d = p.summary()
    assert d["slots"] == 24 and d["blockers"] and "secret" not in str(d) + repr(p)
    assert not list(tmp_path.iterdir())
    with pytest.raises(ValueError, match="whole"):
        ssc.plan(START, START + timedelta(seconds=1))
    monkeypatch.setattr(
        fetch, "_download_files", lambda *a, **kw: pytest.fail("JSOC before validation")
    )
    with pytest.raises((ImportError, RuntimeError)):
        p.run()


def test_full_example(tmp_path, monkeypatch, request):
    f = ("csv", "sqlite", "fits", "png")
    c = ssc.example(tmp_path, formats=f)
    d = c.measure()
    request.node.user_properties.extend(
        [
            (label, int(value))
            for label, value in zip(
                ("Whole spot (px)", "Umbra (px)", "Penumbra (px)"),
                d.n_pixels.tolist()[:3],
                strict=True,
            )
        ]
    )
    assert d.n_pixels.tolist() == [697, 109, 588] * 2
    assert c.summary()["whole_spots"] == 1 and len(c[:]) == 1
    assert d.feature_id.nunique() == 3 and d.spot_key.nunique() == 6
    assert d.n_valid.equals(d.n_pixels)
    assert c.verify()["ok"]
    assert len(c[0].label_mask("whole_spot")) == 64
    with sqlite3.connect(tmp_path / "catalog.sqlite") as db:
        assert db.execute("SELECT COUNT(*) FROM features").fetchone() == (3,)
        assert db.execute("SELECT count(*) FROM coverage").fetchone() == (1,)
    with fits.open(next(x for x in c.files if x.suffix == ".fits"), checksum=True) as hdus:
        assert hdus[0].header["HARPNUM"] == 9999 and hdus[0].header["BUNIT"]
        assert hdus["WHOLE_SPOT"].header["CTYPE1"] == "HPLN-TAN"
        assert hdus["PENUMBRA_ONLY"].data.sum() == 588
    manifest = (tmp_path / "catalog_metadata.json").read_text()
    assert str(tmp_path) not in manifest
    data = json.loads(manifest)
    assert data["settings"]["source"] == "synthetic"
    assert len(data["inventory"]) == 3
    from importlib.resources import files

    import jsonschema

    jsonschema.validate(data, json.loads(files("ssc").joinpath("run.schema.json").read_text()))
    assert main(["inspect", str(tmp_path)]) == 0
    assert main(["verify", str(tmp_path)]) == 0
    before = c.files
    monkeypatch.setattr(
        pipeline, "_contour_one", lambda *a, **k: pytest.fail("unnecessary inference")
    )
    c = resume(tmp_path)
    assert c.files == before
    c = ssc.example(tmp_path, formats=f, style=ssc.PlotStyle(umbra_color="red"))
    assert c.files != before and c.verify()["ok"] and c.cleanup()
    assert c.cleanup() == c.cleanup(dry_run=False)
    assert not c.cleanup()
    product = next(x for x in c.files if x.suffix == ".png")
    product.unlink()
    assert not c.verify()["ok"]
    assert resume(tmp_path).verify()["ok"]
    assert len(pd.read_csv(tmp_path / "catalog.csv")) == 6
    c.select(noaa=19999).export(tmp_path / "selection")
    assert len(pd.read_csv(tmp_path / "selection/catalog.csv")) == 6


def test_distinct_statuses(tmp_path):
    data = tmp_path / "data"
    for i, case in enumerate(("quiet", "unnumbered", "standard", "missing", "overlap")):
        _fixture(data, START + timedelta(hours=i), case=case)
    find_local_files(data)[1][2].unlink()
    with pytest.warns(RuntimeWarning, match="incomplete"):
        c = local(tmp_path, 6)
    assert c.coverage().status.tolist() == [
        "no_spots",
        "no_numbered_harp",
        "missing_magnetogram",
        "detections",
        "detections",
        "missing_continuum",
    ]
    assert c.summary()["gaps"] == 2 and len(c.failure_table()) == 2
    assert c.select(time=START + timedelta(hours=4)).measure().harpnum.nunique() == 2
    d = c.select(time=START + timedelta(hours=3)).measure()
    assert d.loc[d.obs_type == "magnetogram", "valid_fraction"].min() < 1
    with sqlite3.connect(tmp_path / "out/catalog.sqlite") as db:
        assert db.execute("SELECT count(*) FROM coverage").fetchone() == (6,)
    assert main(["verify", str(c.out_dir)]) == 1


def test_empty_batch_and_strict(tmp_path):
    (tmp_path / "data").mkdir()
    with pytest.warns(RuntimeWarning):
        c = local(tmp_path, n=24)
    assert c.summary()["gaps"] == 24
    assert pd.read_csv(c.out_dir / "catalog.csv").empty
    with pytest.raises(ValueError, match="missing continuum"):
        local(tmp_path, n=24, strict=True)
    assert c.summary()["execution"] == "interrupted"


def test_reject_and_preserve_zero(tmp_path):
    _fixture(tmp_path / "data")
    path = find_local_files(tmp_path / "data")[1][0]
    with fits.open(path, mode="update") as hdus:
        hdus[0].header["QUALITY"] = 4
        hdus[0].data[:] = 0
    with pytest.warns(RuntimeWarning):
        c = local(tmp_path, quality="strict")
    assert c.coverage().status.iloc[0] == "rejected_quality"
    fresh = local(tmp_path, quality="flag", resume=False)
    assert fresh.out_dir != c.out_dir and c.coverage().status.iloc[0] == "rejected_quality"
    m = fresh.measure().query("obs_type=='magnetogram'")
    assert np.allclose(m["mean"], 0) and (m["n_valid"] == m["n_pixels"]).all()


def test_failed_retry_preserves_prior_and_recovers(tmp_path, monkeypatch):
    _fixture(tmp_path / "data")
    c = local(tmp_path)
    df = c.measure()
    path = find_local_files(tmp_path / "data")[0][0]
    path.touch()
    with monkeypatch.context() as patch:
        patch.setattr(
            pipeline, "_contour_one", lambda *a, **k: (_ for _ in ()).throw(ValueError("bad frame"))
        )
        with pytest.warns(RuntimeWarning):
            local(tmp_path)
        assert c.coverage().stale.iloc[0] and c.measure().empty
        with c._connect() as db:
            assert db.execute("SELECT count(*) FROM spots").fetchone()[0] == len(df)
        with pytest.raises(ValueError, match="bad frame"):
            local(tmp_path, strict=True)
    assert local(tmp_path).measure().equals(df)
    assert len(pd.read_csv(c.out_dir / "catalog.csv")) == len(df)


def test_interruption_after_move(tmp_path, monkeypatch):
    c = ssc.example(tmp_path, formats=("fits", "csv"))
    original = Progress.install_products
    paths = [p for p in c.files if p.suffix == ".fits"]
    find_local_files(tmp_path / "synthetic_inputs")[0][0].touch()

    def interrupted(*args):
        original(*args)
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(Progress, "install_products", interrupted)
        with pytest.raises(KeyboardInterrupt):
            resume(tmp_path)
    assert all(p.is_file() for p in paths)
    assert c.cleanup() and c.summary()["execution"] == "interrupted"
    assert resume(tmp_path).verify()["ok"]


def test_export_failure_repaired(tmp_path, monkeypatch):
    _fixture(tmp_path / "data")
    original = Progress._snapshot

    def fail_export(self, fmt):
        original(self, fmt)
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(Progress, "_snapshot", fail_export)
        with pytest.raises(OSError, match="disk full"):
            local(tmp_path)
    c = local(tmp_path)
    assert len(c.measure()) == 6 and len(pd.read_csv(c.out_dir / "catalog.csv")) == 6
    assert c.verify()["ok"]
    with pytest.raises(ValueError, match="different"):
        local(tmp_path, n=2)


def test_relink_and_corruption(tmp_path):
    c = ssc.example(tmp_path, formats=("csv",))
    new = tmp_path / "new"
    shutil.move(tmp_path / "synthetic_inputs", new)
    assert not c.verify()["ok"]
    assert c.relink(new).verify()["ok"]
    assert c[0].cutout().data.shape == (64, 64)
    path = tmp_path / "catalog.csv"
    path.write_bytes(b"!" + path.read_bytes()[1:])
    assert not c.verify()["ok"]
    assert resume(tmp_path).verify()["ok"]


def test_partial_jsoc_retry_only_missing(tmp_path, monkeypatch):
    root = tmp_path / "data"
    t1 = START + timedelta(hours=1)
    calls = []

    def download(left, right, **kwargs):
        calls.append((left, right))
        _fixture(root, left, case="unnumbered")
        return dict(zip(("continuum", "magnetogram", "harp"), find_local_files(root), strict=True))

    monkeypatch.setattr(fetch, "_download_files", download)
    monkeypatch.setattr(import_module("ssc.streaming")._Model, "get", lambda self: None)
    opts = dict(
        data_dir=root, out_dir=tmp_path / "out", email="registered@example.org", formats="sqlite"
    )
    with pytest.warns(RuntimeWarning):
        c = ssc.run(START, START + timedelta(hours=2), **opts)
    assert c.summary()["gaps"] == 1
    c = ssc.run(START, START + timedelta(hours=2), **opts)
    assert calls == [(START, START + timedelta(hours=2)), (t1, None)]
    assert not c.summary()["gaps"]
    assert resume(c.out_dir).verify()["ok"] and len(calls) == 2


def test_label_corruption_detected_and_repaired(tmp_path):
    c = ssc.example(tmp_path, formats=("sqlite",))
    with sqlite3.connect(c._path) as db:
        db.execute("UPDATE regions SET labels=?", (b"damaged",))
    assert any("pixel labels" in error for error in c.verify()["errors"])
    assert resume(tmp_path).verify()["ok"]
    assert c[0].whole_spot_mask.sum() == 697


def test_unsafe_replacement_blocked_before_acquisition(tmp_path, monkeypatch):
    c = ssc.example(tmp_path, formats=("sqlite",))
    record = (c.out_dir / "catalog.sqlite").read_bytes()
    monkeypatch.setattr(fetch, "_download_files", lambda *a, **kw: pytest.fail("cannot acquire"))
    monkeypatch.delenv("JSOC_EMAIL", raising=False)
    with pytest.raises(ValueError, match="JSOC_EMAIL"):
        ssc.run(START, out_dir=tmp_path, resume=False)
    assert record == (tmp_path / "catalog.sqlite").read_bytes()
    assert c.verify()["ok"]


def _write_tar(path, entries):
    with tarfile.open(path, "w") as archive:
        for name, data, kind in entries:
            info = tarfile.TarInfo(name=name)
            if kind == "symlink":
                info.type = tarfile.SYMTYPE
                info.linkname = data
                archive.addfile(info)
            else:
                payload = data.encode("utf-8")
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))


def test_jsoc_export_url_tar_and_safety(tmp_path, monkeypatch):
    calls = []
    empty_mode = {"on": False}

    class FakeRequest:
        def __init__(self, query, method):
            self.query = query
            self.method = method

        def wait(self, **kwargs):
            return True

        def download(self, directory):
            out = Path(directory)
            if empty_mode["on"]:
                return pd.DataFrame({"download": []})
            if self.query.startswith(fetch.CONTINUUM_SERIES):
                fname, content = "nested/a.continuum.fits", "cont"
            elif self.query.startswith(fetch.MAGNETOGRAM_SERIES):
                fname, content = "nested/a.magnetogram.fits", "mag"
            else:
                fname, content = "nested/h.bitmap.fits", "harp"
            if self.method == "url-tar":
                tar_path = out / "export.tar"
                _write_tar(
                    tar_path,
                    [(fname, content, "file"), ("nested/README.txt", "ignore", "file")],
                )
                return pd.DataFrame({"download": [str(tar_path)]})
            target = out / Path(fname).name
            target.write_text(content, encoding="utf-8")
            return pd.DataFrame({"download": [str(target)]})

    class FakeClient:
        def export(self, query, *, method, protocol, email):
            calls.append((query, method, protocol))
            return FakeRequest(query, method)

    monkeypatch.setitem(sys.modules, "drms", SimpleNamespace(Client=FakeClient))
    monkeypatch.setattr(fetch, "settings", lambda: {"offline": False})

    url_dir = tmp_path / "url"
    url_files = fetch._download_files(
        START,
        None,
        cadence=60,
        email="registered@example.org",
        data_dir=url_dir,
        poll_seconds=1,
        max_wait_polls=2,
    )
    assert [m for _, m, _ in calls] == ["url", "url", "url"]
    assert all(p.is_file() for group in url_files.values() for p in group)

    calls.clear()
    tar_dir = tmp_path / "tar"
    tar_files = fetch._download_files(
        START,
        None,
        cadence=60,
        email="registered@example.org",
        data_dir=tar_dir,
        poll_seconds=1,
        max_wait_polls=2,
        export_method="url-tar",
    )
    assert [m for _, m, _ in calls] == ["url-tar", "url-tar", "url-tar"]
    assert [p.name for p in tar_files["continuum"]] == ["a.continuum.fits"]
    assert [p.name for p in tar_files["magnetogram"]] == ["a.magnetogram.fits"]
    assert [p.name for p in tar_files["harp"]] == ["h.bitmap.fits"]
    assert tar_files["continuum"][0].parent == (tar_dir / "obs").resolve()
    assert tar_files["harp"][0].parent == (tar_dir / "harp").resolve()
    assert not list(tar_dir.rglob("*.tar"))
    assert not list(tar_dir.rglob("*.txt"))
    assert not list(tar_dir.rglob(".ssc-tar-*"))
    assert not list(tar_dir.rglob("*.part"))

    empty_mode["on"] = True
    empty_files = fetch._download_files(
        START,
        None,
        cadence=60,
        email="registered@example.org",
        data_dir=tmp_path / "empty",
        poll_seconds=1,
        max_wait_polls=2,
        export_method="url-tar",
    )
    assert empty_files == {"continuum": [], "magnetogram": [], "harp": []}

    bad_dir = tmp_path / "extract"
    bad_dir.mkdir()
    for idx, entries in enumerate(
        [
            [("../escape.fits", "bad", "file")],
            [("/abs/escape.fits", "bad", "file")],
            [("link.fits", "/etc/passwd", "symlink")],
            [("dir1/dup.fits", "a", "file"), ("dir2/dup.fits", "b", "file")],
        ]
    ):
        bad_tar = tmp_path / f"bad_{idx}.tar"
        _write_tar(bad_tar, entries)
        with pytest.raises(ValueError, match="unsafe|duplicate"):
            fetch._extract_tar_fits(bad_tar, bad_dir)
    assert not list(bad_dir.iterdir())


def test_custom_batch_size_windows_and_cli(tmp_path, monkeypatch, capsys):
    end = START + timedelta(minutes=12 * 25)
    p = ssc.plan(START, end, cadence=12, batch_size=10, export_method="url-tar")
    assert p.summary()["fresh_exports"] == 9
    assert ssc.plan(START, end, cadence=12, batch_size=25).summary()["fresh_exports"] == 3

    calls = []
    root = tmp_path / "data"

    def download(left, right, **kwargs):
        calls.append((left, right, dict(kwargs)))
        assert "batch_size" not in kwargs
        _fixture(root, left, case="unnumbered")
        return dict(zip(("continuum", "magnetogram", "harp"), find_local_files(root), strict=True))

    monkeypatch.setattr(fetch, "_download_files", download)
    monkeypatch.setattr(import_module("ssc.streaming")._Model, "get", lambda self: None)
    ssc.run(
        START,
        START + timedelta(hours=3),
        cadence=60,
        batch_size=1,
        export_method="url-tar",
        data_dir=root,
        out_dir=tmp_path / "out",
        email="registered@example.org",
        formats=("sqlite",),
    )
    assert len(calls) == 3
    assert all(kw["export_method"] == "url-tar" for _, _, kw in calls)
    assert [(left, right) for left, right, _ in calls] == [
        (START + timedelta(hours=i), START + timedelta(hours=i + 1)) for i in range(3)
    ]

    main(
        [
            "plan",
            START.isoformat(),
            (START + timedelta(days=1)).isoformat(),
            "--cadence",
            "12",
            "--batch-size",
            "120",
            "--export-method",
            "url-tar",
            "--no-progress",
        ]
    )
    out = json.loads(capsys.readouterr().out)
    assert out["slots"] == 120 and out["fresh_exports"] == 3


def test_jsoc_poll_retries_transient_timeout(monkeypatch):
    monkeypatch.setattr(fetch.time, "sleep", lambda _: None)
    attempts = {"n": 0}

    class TransientRequest:
        def wait(self, **kwargs):
            attempts["n"] += 1
            if attempts["n"] < 3:
                raise urllib.error.URLError(TimeoutError("timed out"))
            return True

    fetch._wait_for_export(
        TransientRequest(), "continuum", timeout=10, sleep=0.1, retries_notfound=2
    )
    assert attempts["n"] == 3

    class BadHttpRequest:
        def wait(self, **kwargs):
            raise urllib.error.HTTPError("https://example.org", 404, "Not Found", {}, None)

    with pytest.raises(urllib.error.HTTPError):
        fetch._wait_for_export(
            BadHttpRequest(), "magnetogram", timeout=10, sleep=0.1, retries_notfound=2
        )

    class AlwaysTimeoutRequest:
        def wait(self, **kwargs):
            raise urllib.error.URLError(TimeoutError("still down"))

    clock = iter([0.0, 0.0, 11.0])
    monkeypatch.setattr(fetch.time, "monotonic", lambda: next(clock))
    with pytest.raises(TimeoutError, match="timed out"):
        fetch._wait_for_export(
            AlwaysTimeoutRequest(), "harp", timeout=10, sleep=0.1, retries_notfound=2
        )

    class Http503OnceRequest:
        def __init__(self):
            self.calls = 0

        def wait(self, **kwargs):
            self.calls += 1
            if self.calls == 1:
                raise urllib.error.HTTPError("https://example.org", 503, "Busy", {}, None)
            return True

    req = Http503OnceRequest()
    clock2 = iter([0.0, 0.0, 1.0, 2.0])
    monkeypatch.setattr(fetch.time, "monotonic", lambda: next(clock2))
    fetch._wait_for_export(req, "continuum", timeout=10, sleep=0.1, retries_notfound=2)
    assert req.calls == 2


@pytest.mark.parametrize(
    "drop, expected",
    [
        (("harp",), ("harp",)),
        (("magnetogram", "harp"), ("magnetogram", "harp")),
        (("continuum",), None),
    ],
    ids=["harp_only", "magnetogram_and_harp", "continuum_requests_all"],
)
def test_resume_retries_only_missing_series(tmp_path, monkeypatch, drop, expected):
    from ssc.index import index_path

    root = tmp_path / "data"
    t1 = START + timedelta(hours=1)
    calls = []
    globs = {"continuum": "obs/*.continuum.fits", "magnetogram": "obs/*.magnetogram.fits"}
    globs["harp"] = "harp/*.bitmap.fits"

    def download(left, right, **kwargs):
        calls.append((left, right, kwargs.get("series")))
        if right is not None:
            # Fresh batch: write both slots, then drop selected series at t1.
            _fixture(root, left, case="unnumbered")
            _fixture(root, t1, case="unnumbered")
            stamp = f"{t1:%Y%m%d_%H%M%S}"
            for kind in drop:
                for path in root.glob(globs[kind]):
                    if stamp in path.name:
                        path.unlink()
        else:
            _fixture(root, left, case="unnumbered")
        found = dict(zip(("continuum", "magnetogram", "harp"), find_local_files(root), strict=True))
        wanted = kwargs.get("series") or tuple(found)
        return {k: (v if k in wanted else []) for k, v in found.items()}

    monkeypatch.setattr(fetch, "_download_files", download)
    monkeypatch.setattr(import_module("ssc.streaming")._Model, "get", lambda self: None)
    opts = dict(
        data_dir=root, out_dir=tmp_path / "out", email="registered@example.org", formats="sqlite"
    )
    with pytest.warns(RuntimeWarning):
        c = ssc.run(START, START + timedelta(hours=2), **opts)
    assert c.summary()["gaps"] == 1
    c = ssc.run(START, START + timedelta(hours=2), **opts)
    assert calls == [(START, START + timedelta(hours=2), None), (t1, None, expected)]
    assert not c.summary()["gaps"]
    with sqlite3.connect(index_path(c.out_dir)) as db:
        queries = [
            json.loads(q) for (q,) in db.execute("SELECT queries FROM batches ORDER BY rowid")
        ]
    assert tuple(queries[-1]) == (expected or ("continuum", "magnetogram", "harp"))
    from importlib.resources import files

    import jsonschema

    meta = json.loads((c.out_dir / "catalog_metadata.json").read_text(encoding="utf-8"))
    schema = json.loads(files("ssc").joinpath("run.schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(meta, schema)


def test_download_files_series_subset(tmp_path, monkeypatch):
    calls = []

    class FakeRequest:
        def wait(self, **kwargs):
            return True

        def download(self, directory):
            target = Path(directory) / "h.bitmap.fits"
            target.write_text("harp", encoding="utf-8")
            return pd.DataFrame({"download": [str(target)]})

    class FakeClient:
        def export(self, query, *, method, protocol, email):
            calls.append(query)
            return FakeRequest()

    monkeypatch.setitem(sys.modules, "drms", SimpleNamespace(Client=FakeClient))
    monkeypatch.setattr(fetch, "settings", lambda: {"offline": False})
    kwargs = dict(
        cadence=60,
        email="registered@example.org",
        data_dir=tmp_path,
        poll_seconds=1,
        max_wait_polls=2,
    )
    files = fetch._download_files(START, None, series=("harp",), **kwargs)
    assert len(calls) == 1 and calls[0].startswith(fetch.HARP_SERIES)
    assert files["continuum"] == [] and files["magnetogram"] == []
    assert [p.name for p in files["harp"]] == ["h.bitmap.fits"]
    for bad in (("bogus",), ()):
        with pytest.raises(ValueError, match="series"):
            fetch._download_files(START, None, series=bad, **kwargs)
    assert len(calls) == 1


def test_jsoc_poll_retries_empty_json_only(monkeypatch):
    monkeypatch.setattr(fetch.time, "sleep", lambda _: None)

    class DrmsExportError(RuntimeError):
        pass

    class EmptyJsonOnce:
        calls = 0

        def wait(self, **kwargs):
            self.calls += 1
            if self.calls == 1:
                raise DrmsExportError("Expecting value: line 1 column 1 (char 0) [status=4]")
            return True

    req = EmptyJsonOnce()
    fetch._wait_for_export(req, "continuum", timeout=10, sleep=0.1, retries_notfound=2)
    assert req.calls == 2

    class ResetOnce(EmptyJsonOnce):
        calls = 0

        def wait(self, **kwargs):
            self.calls += 1
            if self.calls == 1:
                raise ConnectionResetError("reset by peer")
            return True

    req = ResetOnce()
    fetch._wait_for_export(req, "harp", timeout=10, sleep=0.1, retries_notfound=2)
    assert req.calls == 2

    class BadQuery:
        calls = 0

        def wait(self, **kwargs):
            self.calls += 1
            raise DrmsExportError("bad recordset [status=4]")

    req = BadQuery()
    with pytest.raises(DrmsExportError, match="bad recordset"):
        fetch._wait_for_export(req, "magnetogram", timeout=10, sleep=0.1, retries_notfound=2)
    assert req.calls == 1


def test_jsoc_poll_empty_json_cap_fails_fast(monkeypatch):
    monkeypatch.setattr(fetch.time, "sleep", lambda _: None)

    class DrmsExportError(RuntimeError):
        pass

    class AlwaysEmptyJson:
        calls = 0

        def wait(self, **kwargs):
            self.calls += 1
            raise DrmsExportError("Expecting value: line 1 column 1 (char 0) [status=4]")

    req = AlwaysEmptyJson()
    with pytest.raises(TimeoutError, match="consecutive empty JSON polls"):
        fetch._wait_for_export(req, "continuum", timeout=2400, sleep=15, retries_notfound=160)
    assert req.calls == fetch.MAX_EMPTY_JSON_POLLS

    class ResetClearsStreak:
        def __init__(self):
            self.calls = 0
            self.sequence = [
                DrmsExportError("Expecting value: line 1 column 1 (char 0) [status=4]"),
                DrmsExportError("Expecting value: line 1 column 1 (char 0) [status=4]"),
                DrmsExportError("Expecting value: line 1 column 1 (char 0) [status=4]"),
                ConnectionResetError("reset by peer"),
                DrmsExportError("Expecting value: line 1 column 1 (char 0) [status=4]"),
                DrmsExportError("Expecting value: line 1 column 1 (char 0) [status=4]"),
                DrmsExportError("Expecting value: line 1 column 1 (char 0) [status=4]"),
            ]

        def wait(self, **kwargs):
            self.calls += 1
            if self.calls <= len(self.sequence):
                raise self.sequence[self.calls - 1]
            return True

    req_reset = ResetClearsStreak()
    fetch._wait_for_export(req_reset, "continuum", timeout=2400, sleep=15, retries_notfound=160)
    assert req_reset.calls == 8


def test_compatible_patch_resume_records_provenance(tmp_path):
    from ssc.progress import Progress

    base = dict(
        version="0.4.7",
        source_sha256="f" * 64,
        start_utc="2010-05-11T00:00:00",
        end_utc="2010-05-20T23:48:00",
        cadence=12,
        data_dir=str(tmp_path / "raw"),
        device="cpu",
        formats=["parquet"],
        columns="all",
        include_regions=True,
        full_disk=False,
        quality="flag",
        source="JSOC",
        style=None,
        harp_tolerance_minutes=6.0,
        extrapolation=None,
    )

    # 1. Compatible patch releases (0.4.1 to 0.4.6) resume cleanly and record resumed_from.
    for old_ver, old_sha in (
        ("0.4.1", "1" * 64),
        ("0.4.2", "2" * 64),
        ("0.4.3", "3" * 64),
        ("0.4.4", "4" * 64),
        ("0.4.5", "5" * 64),
        ("0.4.6", "6" * 64),
    ):
        out = tmp_path / f"from_{old_ver}"
        out.mkdir()
        db = sqlite3.connect(":memory:")
        old_settings = {**base, "version": old_ver, "source_sha256": old_sha}
        Progress(db, out, old_settings).initialize(resume=True)

        p = Progress(
            db,
            out,
            {**base, "export_method": "url-tar", "batch_size": 120, "poll_seconds": 15.0},
        )
        p.initialize(resume=True)
        assert p.resumed_from == {"version": old_ver, "source_sha256": old_sha}
        row = db.execute("SELECT environment FROM segments WHERE id=?", (p.segment,)).fetchone()
        env = json.loads(row[0])
        assert env["software_version"] == "0.4.7"
        assert env["source_sha256"] == "f" * 64
        assert env["resumed_from"] == {"version": old_ver, "source_sha256": old_sha}
        db.close()

    # 2. Scientific/input setting change still fails even from a compatible version.
    out_sci = tmp_path / "bad_sci"
    out_sci.mkdir()
    db = sqlite3.connect(":memory:")
    Progress(db, out_sci, {**base, "version": "0.4.1", "source_sha256": "1" * 64}).initialize(
        resume=True
    )
    with pytest.raises(ValueError, match="cadence"):
        Progress(db, out_sci, {**base, "cadence": 60}).initialize(resume=True)

    # 3. resume=False still fails.
    with pytest.raises(ValueError, match="Cannot resume"):
        Progress(db, out_sci, dict(base)).initialize(resume=False)
    db.close()

    # 4. Unknown/incompatible version still fails.
    out_old = tmp_path / "bad_ver"
    out_old.mkdir()
    db = sqlite3.connect(":memory:")
    Progress(db, out_old, {**base, "version": "0.4.0", "source_sha256": "0" * 64}).initialize(
        resume=True
    )
    with pytest.raises(ValueError, match="version"):
        Progress(db, out_old, dict(base)).initialize(resume=True)
    db.close()

    # 5. Same version with modified source_sha256 still fails.
    out_mod = tmp_path / "bad_mod"
    out_mod.mkdir()
    db = sqlite3.connect(":memory:")
    Progress(db, out_mod, {**base, "source_sha256": "a" * 64}).initialize(resume=True)
    with pytest.raises(ValueError, match="source_sha256"):
        Progress(db, out_mod, dict(base)).initialize(resume=True)
    db.close()

    # 6. Plan.summary() reports compatible 0.4.1 checkpoints as resumable and rejects mismatches.
    import ssc
    from ssc.streaming import settings as streaming_settings

    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    plan_out = tmp_path / "plan_from_041"
    (plan_out / ".ssc").mkdir(parents=True)
    plan = ssc.plan(
        "2010-05-11 00:00:00",
        "2010-05-11 01:00:00",
        cadence=12,
        local=True,
        data_dir=raw_dir,
        out_dir=plan_out,
        formats=("csv",),
        columns="basic",
        device="cpu",
        resume=True,
    )
    old_settings = {
        **streaming_settings(plan._options),
        "version": "0.4.1",
        "source_sha256": "1" * 64,
    }
    db = sqlite3.connect(plan_out / ".ssc" / "index.sqlite")
    Progress(db, plan_out, old_settings).initialize(resume=True)
    db.close()

    summary = plan.summary()
    assert summary["existing"] == "resume"
    assert not any("Resume settings differ" in b for b in summary["blockers"])

    bad_plan = ssc.plan(
        "2010-05-11 00:00:00",
        "2010-05-11 01:00:00",
        cadence=60,
        local=True,
        data_dir=raw_dir,
        out_dir=plan_out,
        formats=("csv",),
        columns="basic",
        device="cpu",
        resume=True,
    )
    bad_summary = bad_plan.summary()
    assert bad_summary["existing"] == "incompatible"
    assert any("Resume settings differ" in b and "cadence" in b for b in bad_summary["blockers"])

    mod_out = tmp_path / "plan_mod_same_ver"
    (mod_out / ".ssc").mkdir(parents=True)
    mod_plan = ssc.plan(
        "2010-05-11 00:00:00",
        "2010-05-11 01:00:00",
        cadence=12,
        local=True,
        data_dir=raw_dir,
        out_dir=mod_out,
        formats=("csv",),
        columns="basic",
        device="cpu",
        resume=True,
    )
    mod_settings = {**streaming_settings(mod_plan._options), "source_sha256": "a" * 64}
    db = sqlite3.connect(mod_out / ".ssc" / "index.sqlite")
    Progress(db, mod_out, mod_settings).initialize(resume=True)
    db.close()
    assert mod_plan.summary()["existing"] == "incompatible"


def test_quiet_sun_zero_harps_and_resume_transport(tmp_path, monkeypatch):
    from datetime import datetime

    from astropy.time import Time

    t0 = datetime(2010, 5, 16, 12, 36, 0)
    t1 = t0 + timedelta(minutes=12)
    t2 = t0 + timedelta(minutes=24)
    end = t0 + timedelta(minutes=36)
    tai = [f"{Time(t, scale='utc').tai.to_datetime():%Y.%m.%d_%H:%M:%S}_TAI" for t in (t0, t1, t2)]

    root = tmp_path / "data"
    out = tmp_path / "out"
    export_calls = []

    class FakeRequest:
        def __init__(self, query, method):
            self.query = query
            self.method = method

        def wait(self, **kwargs):
            return True

        def download(self, directory):
            if self.query.startswith(fetch.HARP_SERIES):
                return pd.DataFrame({"download": []})
            if self.query.startswith(fetch.CONTINUUM_SERIES):
                for t in (t0, t1, t2):
                    _fixture(root, t, case="quiet")
                for hp in (root / "harp").glob("*.bitmap.fits"):
                    hp.unlink()
                paths = sorted((root / "obs").glob("*.continuum.fits"))
            else:
                paths = sorted((root / "obs").glob("*.magnetogram.fits"))
            if self.method == "url-tar":
                tar_path = Path(directory) / "export.tar"
                with tarfile.open(tar_path, "w") as archive:
                    for p in paths:
                        archive.add(p, arcname=p.name)
                return pd.DataFrame({"download": [str(tar_path)]})
            return pd.DataFrame({"download": [str(p) for p in paths]})

    class FakeClient:
        def export(self, query, *, method, protocol, email):
            export_calls.append((query, method))
            return FakeRequest(query, method)

        def query(self, spec, *, key):
            if spec.startswith(fetch.MAGNETOGRAM_720S_SERIES):
                return pd.DataFrame({"T_REC": tai, "QUALITY": [0, 2147961856, 0]})
            if spec.startswith(fetch.HARP_SERIES):
                return pd.DataFrame({"T_REC": [tai[2]]})
            raise AssertionError(f"unexpected query: {spec}")

    monkeypatch.setitem(sys.modules, "drms", SimpleNamespace(Client=FakeClient))
    monkeypatch.setattr(fetch, "settings", lambda: {"offline": False})
    monkeypatch.setattr(import_module("ssc.streaming")._Model, "get", lambda self: None)

    with pytest.warns(RuntimeWarning, match="incomplete"):
        cat = ssc.run(
            t0,
            end,
            cadence=12,
            batch_size=10,
            export_method="url-tar",
            data_dir=root,
            out_dir=out,
            email="registered@example.org",
            formats="sqlite",
            progress=False,
        )
    cov = cat.coverage()
    assert cov["status"].tolist() == ["no_numbered_harp", "missing_harp", "missing_harp"]

    # Confirm resume retries only the two unconfirmed slots (t1, t2) with HARP only,
    # and restores persisted transport settings (url-tar, batch_size=10).
    export_calls.clear()
    seen_opts = []
    real_plan = ssc.cli.plan

    def spy_plan(*args, **kwargs):
        p = real_plan(*args, **kwargs)
        seen_opts.append((p._options["export_method"], p._options["batch_size"]))
        return p

    monkeypatch.setattr(ssc.cli, "plan", spy_plan)
    monkeypatch.setenv("JSOC_EMAIL", "registered@example.org")
    with pytest.warns(RuntimeWarning, match="incomplete"):
        resume(out)
    assert seen_opts == [("url-tar", 10)]
    assert len(export_calls) == 2
    assert all(q.startswith(fetch.HARP_SERIES) and m == "url-tar" for q, m in export_calls)
    assert tai[0] not in export_calls[0][0] and tai[0] not in export_calls[1][0]

    # CLI override changes batch_size without triggering incompatible resume error.
    seen_opts.clear()
    with pytest.warns(RuntimeWarning, match="incomplete"):
        main(["resume", str(out), "--batch-size", "5"])
    assert seen_opts == [("url-tar", 5)]


def test_committed_inventory_not_overwritten_on_resume(tmp_path, monkeypatch):
    import os

    from ssc import progress, records

    committed_file = tmp_path / "committed.bitmap.fits"
    unused_file = tmp_path / "unused.bitmap.fits"
    committed_file.write_bytes(b"original-committed")
    unused_file.write_bytes(b"original-unused")

    db = sqlite3.connect(":memory:")
    db.executescript(progress._SCHEMA)

    orig_c_fp = records.fingerprint(committed_file)
    orig_u_fp = records.fingerprint(unused_file)
    orig_c_meta = {
        "record_utc": "2010-09-23T07:47:26",
        "time_utc": "2010-09-23T07:47:26",
        "HARPNUM": 175,
        "NOAA_AR": 11106,
    }
    orig_u_meta = {
        "record_utc": "2010-09-23T08:00:00",
        "time_utc": "2010-09-23T08:00:00",
        "HARPNUM": 176,
        "NOAA_AR": 0,
    }
    orig_c_src = [*orig_c_fp, "a" * 64, orig_c_meta]
    orig_u_src = [*orig_u_fp, "b" * 64, orig_u_meta]

    db.execute(
        "INSERT INTO inventory VALUES(?,?,?,?,?,?)",
        (
            orig_c_fp[0],
            "harp",
            orig_c_meta["record_utc"],
            orig_c_meta["time_utc"],
            175,
            json.dumps(orig_c_src),
        ),
    )
    db.execute(
        "INSERT INTO inventory VALUES(?,?,?,?,?,?)",
        (
            orig_u_fp[0],
            "harp",
            orig_u_meta["record_utc"],
            orig_u_meta["time_utc"],
            176,
            json.dumps(orig_u_src),
        ),
    )
    db.execute(
        "INSERT INTO observations(time,slot,inputs) VALUES(?,?,?)",
        (
            "2010-09-23T07:47:26",
            "2010-09-23T07:48:00",
            json.dumps([orig_c_src]),
        ),
    )

    # Touch both files so fingerprint() mtime changes (simulating re-export).
    os.utime(committed_file, (orig_c_fp[2] / 1e9 + 60, orig_c_fp[2] / 1e9 + 60))
    os.utime(unused_file, (orig_u_fp[2] / 1e9 + 60, orig_u_fp[2] / 1e9 + 60))

    calls = []

    def fake_describe(path, kind):
        calls.append((Path(path), kind))
        fp = records.fingerprint(path)
        meta = dict(orig_c_meta if Path(path) == committed_file else orig_u_meta)
        meta["NOAA_ARS"] = "11106"
        meta["NOAA_NUM"] = 1
        return [*fp, "c" * 64, meta]

    monkeypatch.setattr(records, "describe", fake_describe)

    # 1. register() must preserve the committed inventory row and refresh only the unused row.
    records.register(
        db,
        {"continuum": [], "magnetogram": [], "harp": [committed_file, unused_file]},
    )
    c_row = json.loads(
        db.execute("SELECT details FROM inventory WHERE path=?", (str(committed_file),)).fetchone()[
            0
        ]
    )
    u_row = json.loads(
        db.execute("SELECT details FROM inventory WHERE path=?", (str(unused_file),)).fetchone()[0]
    )
    assert c_row == orig_c_src
    assert u_row[4]["NOAA_ARS"] == "11106"
    assert calls == [(unused_file, "harp")]

    # 2. records() startup refresh still removes deleted inventory entries so local
    # modifications/removals are detected on resume.
    committed_file.unlink()
    unused_file.unlink()
    list(
        records.records(
            db,
            START,
            START + timedelta(minutes=12),
            360,
            local=True,
            preflight=lambda: None,
            data_dir=tmp_path,
            cadence=12,
        )
    )
    c_after = db.execute(
        "SELECT details FROM inventory WHERE path=?", (str(committed_file),)
    ).fetchone()
    u_after = db.execute(
        "SELECT details FROM inventory WHERE path=?", (str(unused_file),)
    ).fetchone()
    assert c_after is None
    assert u_after is None
    db.close()
