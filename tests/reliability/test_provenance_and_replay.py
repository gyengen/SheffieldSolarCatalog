"""Public interfaces, portable methods, citations and release evidence."""

import json
import sqlite3

import pandas as pd
import pytest
from astropy.io import fits

import ssc
from ssc.analysis import REGION, REGION_ENRICHED
from ssc.atmosphere import TABLES, fields
from ssc.cli import main
from ssc.example import _run_example
from ssc.metrics import FIELD
from ssc.provenance import product


def test_dictionary_covers_every_table():
    names = set(ssc.output_columns("all")) | set(REGION) | set(REGION_ENRICHED)
    for table in TABLES:
        names.update(fields(table, ssc.PotentialField(columns="all")))
    assert names == set(ssc.describe())
    assert all("experimental" in ssc.describe(k).lower() for k in FIELD)
    assert "Mx" in ssc.describe("unsigned_flux_mx")
    assert "tested" in ssc.describe("lat_deg") and "tested" in ssc.describe("area_msh")
    with pytest.raises(ValueError, match="unsigned_flux_mx"):
        ssc.describe("unsign_flux_mx")


def test_read_only_plan_storage_time_and_cli(tmp_path, capsys):
    dates = ("2023-07-01", "2023-07-01T04:00")
    future = tmp_path / "future"
    opts = ssc.plan(*dates, out_dir=future, cadence=30)
    assert opts.summary()["estimated_remaining_seconds"] is None
    estimate = opts.summary(seconds_per_slot=3.25)
    assert estimate["estimated_new_raw_MiB"] == 8 * 130
    assert estimate["estimated_remaining_seconds"] == 26
    assert estimate["estimated_new_output_MiB"] > 0
    assert not future.exists()
    with pytest.raises(ValueError):
        opts.summary(seconds_per_slot=-1)
    with pytest.raises(TypeError):
        ssc.plan(*dates, progress="False")
    path = tmp_path / "recipe.json"
    main(["plan", *dates, "--save-config", str(path), "--seconds-per-slot", "4", "--no-progress"])
    assert json.loads(capsys.readouterr().out)["estimated_remaining_seconds"] == 16
    assert path.is_file()


def test_benchmark_time_requires_matching_verified_workload(tmp_path):
    p = ssc.plan("2023-07-01", "2023-07-01T04:00", formats=("csv",), local=True)
    file = tmp_path / "pilot.json"
    data = dict(
        workload="local HMI",
        formats=["csv"],
        verification=dict(ok=True),
        summary=dict(slots=2, gaps=0),
        wall_seconds=12.0,
    )
    file.write_text(json.dumps(data))
    assert p.summary(benchmark=file)["estimated_remaining_seconds"] == 24
    for changes in (
        dict(formats=["sqlite"]),
        dict(workload="synthetic"),
        dict(verification=dict(ok=False)),
        dict(summary=dict(slots=0, gaps=0)),
        dict(summary=dict(slots=3, gaps=1)),
    ):
        file.write_text(json.dumps({**data, **changes}))
        with pytest.raises(ValueError):
            p.summary(benchmark=file)


def test_portable_recipe_hides_paths_credentials_and_locks_code(tmp_path):
    plan = ssc.plan(
        "2023-07-01",
        email="private@example.org",
        data_dir=tmp_path / "raw-private",
        columns=["area_msh", "lon_deg"],
        formats=("sqlite", "png"),
        style=ssc.PlotStyle(png_dpi=120),
        quality="strict",
        extrapolation=ssc.PotentialField(heights_mm=[0, 5]),
    )
    path = plan.save_config(tmp_path / "recipe.json")
    text = path.read_text()
    assert "private" not in text and str(tmp_path) not in text
    assert not (tmp_path / "raw-private").exists()
    with pytest.raises(FileExistsError):
        plan.save_config(path)
    restored = ssc.load_config(path)
    target = restored.save_config(tmp_path / "again.json")
    assert json.loads(target.read_text()) == json.loads(text)
    loaded = json.loads(text)
    for bad in (
        dict(version="other"),
        dict(source_sha256="0" * 64),
        dict(options={**loaded["options"], "peak_height": 3}),
        dict(checkpoint_sha256="abc"),
    ):
        path.write_text(json.dumps({**loaded, **bad}))
        with pytest.raises(ValueError):
            ssc.load_config(path)


def test_checkpoint_digest_cannot_be_silently_substituted(tmp_path, monkeypatch):
    recipe = ssc.plan("2023-07-01").save_config(tmp_path / "r.json")
    spec = json.loads(recipe.read_text())
    spec["checkpoint_sha256"] = "a" * 64
    recipe.write_text(json.dumps(spec))
    monkeypatch.setenv("SSC_UNET_MODEL_SHA256", "b" * 64)
    with pytest.raises(ValueError, match="archived checkpoint"):
        ssc.load_config(recipe).run()


def test_products_are_citable_verifiable_and_experimental(tmp_path, capsys):
    c = ssc.example(tmp_path, formats=("fits", "csv", "html", "sqlite"), progress=True)
    err = capsys.readouterr().err
    assert "SSC observations" in err and "ETA" in err
    assert c.verify()["ok"]
    info = json.loads((tmp_path / "catalog_metadata.json").read_text())
    assert "experimental" in info["field_definitions"]["unsigned_flux_mx"].lower()
    assert "mean_bz" not in info["field_definitions"]
    assert info["method"]["measurement_status"]["magnetic"] == "experimental"
    assert info["method"]["umbra"] == info["model"]["umbra_refinement"]
    assert info["model"]["harp_member_codes"] == [33, 34]
    assert "bitmap codes 33 and 34" in info["method"]["harp"]
    assert c.describe("lon_deg") == ssc.describe("lon_deg")
    for name in ("run_config.json", "CITATION.bib", "METHODS.md"):
        assert tmp_path / name in c.files
        assert info["files"][name] == product(tmp_path / name)
    methods = c.methods()
    assert info["method"]["harp"] in methods
    assert "K-means" in methods and "10.3847/1538-4357/ae22d6" in methods
    assert "synthetic" in methods and "experimental" in methods
    assert "MorphACWE" not in methods and c.summary()["run_id"] in methods
    assert c.cite("bibtex") in (tmp_path / "CITATION.bib").read_text()
    assert "experimental" in (tmp_path / "report.html").read_text()
    with sqlite3.connect(tmp_path / "catalog.sqlite") as db:
        assert db.execute(
            "SELECT umbra_method,magnetic_status,potential_field_status FROM metadata"
        ).fetchone() == ("K-means", "experimental", "experimental")
    headers = [fits.getheader(p) for p in c.files if p.suffix == ".fits"]
    assert any(h.get("MAGSTAT") == "experimental" for h in headers)
    assert main(["methods", str(tmp_path)]) == 0
    assert methods in capsys.readouterr().out
    (tmp_path / "METHODS.md").write_text("edited")
    assert not c.verify()["ok"]


def test_synthetic_replay_including_unsplit(tmp_path, capsys):
    source = _run_example(
        tmp_path / "first",
        ("csv", "sqlite"),
        True,
        None,
        ["standard", "unsplit", "quiet"],
        columns=["area_msh", "quality_flags"],
        progress=False,
    )
    assert "SSC observations" not in capsys.readouterr().err
    plan = ssc.load_config(source.save_config(tmp_path / "copy.json"), out_dir=tmp_path / "other")
    assert plan.summary()["blockers"] == []
    replayed = plan.run()
    assert replayed.out_dir == tmp_path / "other"
    assert replayed.verify()["ok"] and source.parameters() == replayed.parameters()
    assert source.summary()["run_id"] != replayed.summary()["run_id"]
    pd.testing.assert_frame_equal(source.measure(), replayed.measure())
    assert main(["resume", str(replayed.out_dir)]) == 0


def test_doctor_and_citation_cli_redaction(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("SSC_UNET_CHECKPOINT", str(tmp_path / "private.pth"))
    monkeypatch.setenv("SSC_UNET_MODEL_URL", "https://example.com/secret-token")
    monkeypatch.setenv("JSOC_EMAIL", "private@example.org")
    assert main(["doctor", "--device", "cpu"]) == 1
    text = capsys.readouterr().out
    assert "private" not in text and "secret-token" not in text
    assert json.loads(text)["checkpoint"] == "unconfigured"
    assert main(["cite", "--bibtex"]) == 0
    assert capsys.readouterr().out.strip() == ssc.cite("bibtex")
    assert main(["describe", "signed_flux_mx"]) == 0
    assert "experimental" in capsys.readouterr().out.lower()
    with pytest.raises(SystemExit) as exited:
        main(["--version"])
    assert exited.value.code == 0
    assert capsys.readouterr().out.strip() == f"ssc {ssc.__version__}"
    from importlib import metadata

    try:
        assert metadata.version("sheffield-solar-catalog") == ssc.__version__
    except metadata.PackageNotFoundError:
        pass
    with pytest.raises(ValueError):
        ssc.cite("unknown")


def test_methods_real_metadata_does_not_conflate_network_and_simulation():
    from ssc.provenance import method
    from ssc.publication import methods
    from ssc.streaming import settings

    cfg = settings(ssc.plan("2023-07-01", local=True)._options)
    base = dict(
        settings=cfg,
        method=method(),
        coverage={"detections": 1},
        gaps=0,
        execution="finished",
        run_id="test",
        model={"checkpoint_sha256": "a" * 64},
    )
    draft = methods(base)
    assert "synthetic" not in draft and "a" * 64 in draft and "hmi.ic_45s" in draft
    assert "10.3847/1538-4357/adac5e" in draft and "validation is pending" in draft
    assert "lacks a recorded checkpoint" in methods({**base, "model": {}})
    incomplete = methods({**base, "coverage": {"missing_harp": 1}, "gaps": 1})
    assert "1 incomplete" in incomplete and "K-means" not in incomplete
