"""Analytic solutions, quality controls, round trips and optional hardware parity."""

import sqlite3

import numpy as np
import pandas as pd
import pytest

import ssc
from ssc.cli import resume
from ssc.potential import decay, layers, structure


@pytest.mark.parametrize(
    "shape",
    [(29, 48), (32, 37), (61, 63)],
    ids=[
        "grid_29x48",
        "grid_32x37",
        "grid_61x63",
    ],
)
def test_harmonic_and_dc(shape, request):
    y, x = np.indices(shape)
    kx, ky = 4 * np.pi / shape[1], 2 * np.pi / shape[0]
    phase = x * kx + y * ky
    k = np.hypot(kx, ky)
    b = 9 + np.cos(phase)
    for z, (bx, by, bz) in zip([0, 1, 4], layers(b, 1, [0, 1, 4], pad=False), strict=True):
        amp = np.exp(-k * z)
        for component, (value, want) in zip(
            "xyz",
            [
                (bx, kx / k * np.sin(phase) * amp),
                (by, ky / k * np.sin(phase) * amp),
                (bz, 9 + np.cos(phase) * amp),
            ],
            strict=True,
        ):
            request.node.user_properties.append(
                (
                    f"Height {z}, component {component}, maximum absolute error",
                    float(np.max(np.abs(value - want))),
                )
            )
            np.testing.assert_allclose(value, want, atol=2e-13)


def test_boundary_divergence_and_curl(request):
    y, x = np.indices((128, 192))
    boundary = np.cos(2 * np.pi * x / 192) * np.cos(2 * np.pi * y / 128)
    np.testing.assert_allclose(next(layers(boundary, 0.5, [0]))[2], boundary, atol=1e-13)
    before, field, after = layers(boundary, 1, [0.99, 1, 1.01], pad=False)

    def dx(a):
        return (np.roll(a, -1, 1) - np.roll(a, 1, 1)) / 2

    def dy(a):
        return (np.roll(a, -1, 0) - np.roll(a, 1, 0)) / 2

    bx, by, bz = field
    xz, yz, zz = (np.asarray(after) - before) / 0.02
    residuals = (dx(bx) + dy(by) + zz, dy(bz) - yz, xz - dx(bz), dx(by) - dy(bx))
    for label, err in zip(("Divergence", "Curl x", "Curl y", "Curl z"), residuals, strict=True):
        request.node.user_properties.append(
            (label + " maximum absolute residual", float(abs(err).max()))
        )
        assert abs(err).max() < 3e-5


def test_pil(request):
    y, x = np.indices((64, 80))
    b = (x - 39.5) * 100
    m, pil = structure(b, np.ones_like(b, bool), 1)
    request.node.user_properties.extend(
        [
            ("PIL length (Mm)", float(m["pil_length_mm"])),
            ("Flux imbalance", float(m["flux_imbalance"])),
        ]
    )
    assert m["pil_length_mm"] == pytest.approx(63)
    assert m["strong_pil_length_mm"] == pytest.approx(63)
    assert abs(m["tilt_deg"]) < 1e-8
    assert m["flux_imbalance"] == pytest.approx(0)
    assert pil.any() and m["near_strong_pil_flux_mx"] > 0


def test_reference_heights():
    h = np.geomspace(1, 32, 31)
    idx, critical = decay(h, np.exp(-0.5 * np.log(h) ** 2))
    np.testing.assert_allclose(idx, np.log(h), atol=1e-12)
    for t in (1, 1.5, 2):
        assert critical[f"h{int(10 * t)}_mm"] == pytest.approx(np.exp(t))
    idx, critical = decay([0, 1, 2, 4], [3, 2, 0, 0])
    assert np.isnan(idx).all() and all(np.isnan(x) for x in critical.values())


@pytest.mark.parametrize(
    "kw",
    [
        {"heights_mm": [2, 1]},
        {"heights_mm": [np.nan]},
        {"columns": ["free_energy"]},
        {"targets": ["unknown"]},
        {"device": "bad"},
    ],
    ids=[
        "descending_heights",
        "nan_height",
        "unsupported_free_energy_column",
        "unknown_target",
        "invalid_device",
    ],
)
def test_settings(kw):
    with pytest.raises(ValueError):
        ssc.PotentialField(**kw)


def test_model_roundtrip(tmp_path, request):
    import matplotlib.pyplot as plt

    cfg = ssc.PotentialField(
        heights_mm=[1, 2, 4, 8],
        columns="all",
        targets=["region", "whole_spot", "umbra", "penumbra_only"],
        save_cube=True,
        device="cpu",
    )
    c = ssc.example(tmp_path, formats=("csv", "sqlite", "html"), extrapolation=cfg)
    assert c.verify()["ok"] and len(pd.read_csv(tmp_path / "catalog.csv").columns) == 13
    assert "Potential field model" in (tmp_path / "report.html").read_text()
    assert len(list(tmp_path.rglob("layer*.npz"))) == 5
    assert c.umbrae("all").boundary_intensity.iloc[0] > 0
    assert c.umbrae("all").boundary_field_g.iloc[0] > 0
    df = c.atmospheric_table()
    request.node.user_properties.append(("Potential field rows", len(df)))
    assert len(df) == 20
    e = df[df.feature == "region"].potential_energy_erg
    assert e.iloc[0] == 0 and (e.diff().dropna() > 0).all()
    assert c.atmospheric_table("decay_index").decay_index.notna().sum() == 4
    with sqlite3.connect(tmp_path / "catalog.sqlite") as db:
        assert db.execute("select count(*) from potential_field").fetchone()[0] == 20
    assert c.select(noaa=1).atmospheric_table().empty
    c.export(tmp_path / "extract", formats=["csv", "sqlite"])
    assert len(pd.read_csv(tmp_path / "extract/potential_field.csv")) == 20
    c = resume(tmp_path)
    assert c.verify()["ok"] and len(c.atmospheric_table()) == 20
    p = c.extrapolate(heights_mm=[1, 2, 4, 8], device="cpu")
    np.testing.assert_allclose(
        p.measure().mean_bh, df[df.feature != "penumbra_only"].mean_bh, rtol=1e-5
    )
    for fig in [p.plot(2), p.plot_profile(), p.plot_decay_index()]:
        plt.close(fig)


def test_optional_and_custom(tmp_path, monkeypatch):
    from ssc import measure
    from ssc.potential import remap

    c = ssc.example(tmp_path, formats=["csv"])
    assert not (tmp_path / "potential_field.csv").exists()
    with pytest.raises(ValueError):
        c.atmospheric_table()
    p = c.extrapolate(
        out_dir=tmp_path / "post", heights_mm=[2], columns=["mean_bz"], targets=["region"]
    )
    assert len(p.measure()) == 2 and "mean_b" not in p.measure()

    curv = c.extrapolate(heights_mm=[69.5, 69.6], targets=["region"], device="cpu").measure()
    flags = dict(zip(curv["height_mm"], curv["quality_flags"], strict=True))
    assert "curvature" not in flags[69.5] and "curvature" in flags[69.6]

    _, roi_base, _, _, _ = remap(c[0])
    monkeypatch.setattr(measure, "SOLAR_RADIUS_KM", measure.SOLAR_RADIUS_KM * 2)
    _, roi_scaled, _, _, _ = remap(c[0])
    assert roi_scaled.sum() > 3 * roi_base.sum()


def test_parquet_model(tmp_path):
    pytest.importorskip("pyarrow")
    c = ssc.example(tmp_path, formats=["parquet"], extrapolation=True)
    assert c.verify()["ok"]
    df = pd.read_parquet(tmp_path / "potential_field.parquet")
    assert set(df.feature) == {"region", "whole_spot", "umbra"}


@pytest.mark.cuda
@pytest.mark.torch
def test_gpu():
    torch = pytest.importorskip("torch")
    if not torch.cuda.is_available():
        pytest.skip("CUDA hardware unavailable")
    a = np.random.default_rng(42).normal(size=(120, 131))
    np.testing.assert_allclose(
        next(layers(a, 0.5, [2], "cpu")), next(layers(a, 0.5, [2], "cuda")), atol=1e-10
    )


def test_cuda_device_routing(tmp_path, monkeypatch):
    from ssc import atmosphere, planning

    assert ssc.PotentialField(device="cuda:0").device == "cuda:0"
    assert ssc.PotentialField(device="cuda:12").device == "cuda:12"
    with pytest.raises(ValueError):
        ssc.PotentialField(device="cuda:bad")
    with pytest.raises(ValueError, match="cuda:N"):
        next(layers(np.zeros((4, 4)), 1.0, [0], "cuda:bad"))

    seen_hardware = []
    seen_layers = []

    def fake_hardware(device):
        seen_hardware.append(device)
        return "cuda:0" if device in ("auto", "cuda") else device

    def fake_layers(boundary, step, heights, device="cpu", pad=True):
        seen_layers.append(device)
        return layers(boundary, step, heights, device="cpu", pad=pad)

    monkeypatch.setattr(planning, "hardware", fake_hardware)
    monkeypatch.setattr(atmosphere, "layers", fake_layers)

    ssc.plan(
        "2023-07-01 11:59:23",
        local=True,
        out_dir=tmp_path / "plan",
        extrapolation=ssc.PotentialField(device="cuda:0"),
    )
    assert seen_hardware == ["cuda:0"]

    c = ssc.example(tmp_path / "run", formats=("csv",))
    auto_profiles = c.extrapolate(heights_mm=[2], targets=["region"], device="auto")
    assert auto_profiles.measure()["device"].eq("cuda:0").all()
    indexed_profiles = c.extrapolate(heights_mm=[2], targets=["region"], device="cuda:1")
    assert indexed_profiles.measure()["device"].eq("cuda:1").all()
    assert seen_layers == ["cuda:0", "cuda:1"]
