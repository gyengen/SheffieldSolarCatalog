"""Public preferences, acquisition failure isolation and reporter regression checks."""

import json
import xml.etree.ElementTree as ET

import pytest

import ssc
from ssc import configuration, neural
from ssc.verification import runner
from ssc.verification.acquisition import CHECKS, Acquisition
from ssc.verification.report import Report


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    for key in (*configuration.ENV.values(), "SSC_TEST_DATA", "SSC_UNET_CHECKPOINT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("SSC_CONFIG_FILE", str(tmp_path / "prefs.json"))


def test_private_preferences_and_reset(tmp_path):
    root = tmp_path / "solar"
    root.mkdir()
    raw = root / "keep.fits"
    raw.write_bytes(b"keep")
    result = ssc.configure(
        email="private@example.org", working_dir=root, device="cpu", formats=["csv"]
    )
    assert result["email"] == "*** (configured)" and "private@example.org" not in repr(result)
    ssc.configure(progress=False)
    assert ssc.configure()["formats"] == ["csv"]
    assert ssc.configure()["data_dir"] == str(root / "ssc_data")
    assert ssc.configure(reset=True)["email"] is None
    assert raw.read_bytes() == b"keep" and not configuration._path().exists()


def test_explicit_environment_and_saved_precedence(monkeypatch, tmp_path):
    ssc.configure(email="saved@example.org", device="cuda", resume=False, working_dir=tmp_path)
    assert ssc.plan("2012-01-01")._options["email"] == "saved@example.org"
    monkeypatch.setenv("JSOC_EMAIL", "env@example.org")
    monkeypatch.setenv("SSC_DEVICE", "cpu")
    current = ssc.plan("2012-01-01")._options
    assert current["email"] == "env@example.org" and current["device"] == "cpu"
    explicit = ssc.plan(
        "2012-01-01", email="explicit@example.org", device="auto", resume=True
    )._options
    assert explicit["email"] == "explicit@example.org" and explicit["device"] == "auto"
    assert explicit["resume"] and not current["resume"]
    assert current["out_dir"] == tmp_path / "ssc_output"


def test_invalid_preferences_preserve_last_good_file():
    ssc.configure(device="cpu")
    saved = configuration._path().read_bytes()
    for change in (
        dict(device="gpu"),
        dict(offline="yes"),
        dict(email="bad"),
        dict(formats=["txt"]),
        dict(columns="missing"),
        dict(threshold=0),
    ):
        with pytest.raises((ValueError, TypeError)):
            ssc.configure(**change)
        assert configuration._path().read_bytes() == saved


def test_offline_blocks_models_and_exports(tmp_path):
    ssc.configure(offline=True, working_dir=tmp_path, model_dir="cache")
    assert ssc.plan("2012-01-01")._options["local"]
    assert ssc.plan("2012-01-01", local=False)._options["local"] is False
    recipe_path = ssc.plan("2012-01-01", local=False).save_config(tmp_path / "jsoc.json")
    assert ssc.load_config(recipe_path)._options["local"] is False
    assert neural._checkpoint_path().parent == tmp_path / "cache"
    with pytest.raises(RuntimeError, match="Offline"):
        neural.ensure_checkpoint()
    with pytest.raises(RuntimeError, match="Offline"):
        ssc.download("2012-01-01")
    with pytest.raises(RuntimeError, match="Offline mode prevents JSOC downloads"):
        ssc.run("2012-01-01", local=False, email="a@b.org", out_dir=tmp_path / "jsoc_off")
    assert not (tmp_path / "ssc_data").exists()


def test_missing_email_blocks_only_dependent_checks(tmp_path):
    checks = Acquisition("online", tmp_path)
    assert checks.check("science")[0] == "blocked"
    assert checks.results["email"][0] == "failed"
    assert "ssc.configure" in checks.results["email"][1]
    assert sum(x[0] == "blocked" for x in checks.results.values()) == len(CHECKS) - 1


def test_service_exception_is_redacted(tmp_path, monkeypatch):
    secret = "private@example.org"
    check = Acquisition("online", tmp_path, secret)

    def unavailable():
        raise OSError("address=" + secret)

    monkeypatch.setattr(check, "check_connectivity", unavailable)
    assert check.check("registration")[0] == "blocked"
    assert check.results["connectivity"][0] == "failed"
    assert secret not in repr(check.results)


def test_local_input_never_contacts_jsoc(tmp_path):
    check = Acquisition("local", tmp_path)
    assert check.check("integrity")[0] == "failed"
    assert check.check("science")[0] == "blocked"
    assert all(check.results[k][0] == "skipped" for k in list(CHECKS)[:5])


def test_html_and_machine_results_agree(tmp_path):
    report = Report(
        tmp_path, {"geometry": runner.SUITES["geometry"]}, {"ssc": "test", "started": "now"}
    )
    report.results.append(
        dict(
            suite="geometry",
            nodeid="tests/geometry/test_a.py::test_a",
            title="Check <unsafe>",
            criterion="Area < 1",
            status="failed",
            seconds=0.1,
            note="inspect input",
            measurements={"area": 2.5},
        )
    )
    report.write()
    assert report.exit_code == 1 and report.failed == 1
    assert "&lt;unsafe&gt;" in report.html_path.read_text(encoding="utf-8")
    assert json.loads((tmp_path / "report.json").read_text())["summary"]["failed"] == 1
    assert ET.parse(tmp_path / "results.xml").find(".//failure") is not None
    assert ET.parse(tmp_path / "results.xml").find(".//property").get("value") == "2.5"
    assert "Area &lt; 1" in report.html_path.read_text(encoding="utf-8")
    assert (
        json.loads((tmp_path / "report.json").read_text())["results"][0]["measurements"]["area"]
        == 2.5
    )
    for name, info in runner.SUITES.items():
        assert set(info["criteria"]) == set(CHECKS if name == "acquisition" else info["cases"])


def test_worker_failure_is_incomplete(tmp_path, monkeypatch):
    def interrupted(*args):
        raise OSError("private@example.org")

    monkeypatch.setattr(runner, "_execute", interrupted)
    ssc.configure(email="private@example.org")
    report = ssc.self_test(suite="geometry", offline=True, out_dir=tmp_path / "check")
    assert report.status == "incomplete" and report.exit_code == 2
    assert report.incomplete == 49
    assert len(ET.parse(report.directory / "results.xml").findall(".//testcase")) == 49
    assert all(
        "private@example.org" not in p.read_text(encoding="utf-8")
        for p in report.directory.iterdir()
    )


def test_all_skipped_cannot_pass(tmp_path):
    report = Report(tmp_path, {}, {})
    report.results = [dict(suite="acquisition", status="skipped")]
    assert report.status == "incomplete"
    assert report.summary()["skipped"] == 1


def test_cache_integrity(tmp_path):
    from ssc.verification.acquisition import cached_slot, publish_cache

    raw, cache = tmp_path / "raw", tmp_path / "cache"
    raw.mkdir()
    for i in range(19):
        (raw / f"{i}.fits").write_bytes(bytes([i]))
    publish_cache(raw, cache)
    first = cached_slot(cache)
    assert first is not None
    (raw / "0.fits").unlink()
    with pytest.raises(ValueError):
        publish_cache(raw, cache)
    assert cached_slot(cache) == first
    (first / "1.fits").write_bytes(b"changed")
    assert cached_slot(cache) is None


def test_science_fingerprint(tmp_path):
    import numpy as np
    from astropy.io import fits

    from ssc.verification.acquisition import science_signature

    path = tmp_path / "probe.fits"
    hdu = fits.PrimaryHDU(np.array([[0.0, np.nan], [3.0, 4.0]]))

    def signature():
        hdu.writeto(path, overwrite=True)
        return science_signature(path)

    original = signature()
    hdu.header["COMMENT"] = "Export policy"
    assert signature() == original
    hdu.header["CRPIX1"] = 2.0
    assert signature()["metadata"] != original["metadata"]
    hdu.data[0, 0] = 1.0
    assert signature()["pixels"] != original["pixels"]


def test_resume_respects_saved_mode_and_preferences(tmp_path):
    from ssc.cli import resume

    run_dir = tmp_path / "run"
    c = ssc.example(run_dir, formats=("csv",))
    ssc.configure(resume=False)
    resumed = resume(run_dir)
    assert resumed.out_dir == c.out_dir
    assert not list(run_dir.glob("run-*"))
    assert resumed.verify()["ok"]

    ssc.configure(offline=True)
    assert resume(run_dir).out_dir == c.out_dir

    import sqlite3

    with sqlite3.connect(run_dir / ".ssc/index.sqlite") as db:
        cfg = json.loads(db.execute("SELECT settings FROM run").fetchone()[0])
        cfg["source"] = "JSOC"
        db.execute("UPDATE run SET settings = ?", (json.dumps(cfg),))
    with pytest.raises(RuntimeError, match="Offline mode is enabled"):
        resume(run_dir)
