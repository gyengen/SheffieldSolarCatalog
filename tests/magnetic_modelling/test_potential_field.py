"""Analytic solutions, quality controls, round trips and optional hardware parity."""

import sqlite3

import numpy as np
import pandas as pd
import pytest

import ssc
from ssc.cli import resume
from ssc.potential import decay, diagnostics, layers, structure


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


def test_pil_active_region_and_bipole_scaling():
    rng = np.random.default_rng(42)

    # Pure quiet-Sun noise and unipolar patches must yield no active PIL.
    qs = rng.normal(0.0, 12.0, size=(120, 120))
    m_qs, pil_qs = structure(qs, np.ones_like(qs, bool), 0.5)
    assert not pil_qs.any()
    assert m_qs["pil_length_mm"] == 0.0
    assert np.isnan(m_qs["polarity_separation_mm"])

    uni = np.full((80, 80), 300.0)
    m_uni, pil_uni = structure(uni, np.ones_like(uni, bool), 0.5)
    assert not pil_uni.any()
    assert np.isnan(m_uni["polarity_separation_mm"])

    # A compact buried-monopole bipole inside a large noisy ROI must stay invariant
    # to quiet-Sun background noise and reproduce the ~d/2 critical-height scaling.
    step = 0.5
    yy, xx = np.indices((240, 240))
    xc, yc = (xx - 120) * step, (yy - 120) * step
    z0, sep_true = 5.0, 30.0
    half = sep_true / 2.0
    bz = (
        2500.0
        * (z0**3)
        * (((xc - half) ** 2 + yc**2 + z0**2) ** -1.5 - ((xc + half) ** 2 + yc**2 + z0**2) ** -1.5)
    )
    bz_noisy = bz + rng.normal(0.0, 10.0, size=bz.shape)
    roi = np.ones_like(bz, bool)

    m_clean, pil_clean = structure(bz, roi, step)
    m_noisy, pil_noisy = structure(bz_noisy, roi, step)
    assert abs(m_noisy["polarity_separation_mm"] - m_clean["polarity_separation_mm"]) < 0.2
    assert abs(m_noisy["pil_length_mm"] - m_clean["pil_length_mm"]) < 1.0

    heights = np.concatenate([[0.0], np.arange(1.0, 41.0, 1.0)])
    bh_clean = [
        np.hypot(bx[pil_clean], by[pil_clean]).mean() for bx, by, _ in layers(bz, step, heights)
    ]
    bh_noisy = [
        np.hypot(bx[pil_noisy], by[pil_noisy]).mean()
        for bx, by, _ in layers(bz_noisy, step, heights)
    ]
    _, c_clean = decay(heights, bh_clean)
    _, c_noisy = decay(heights, bh_noisy)
    assert abs(c_noisy["h15_mm"] - c_clean["h15_mm"]) < 0.3
    assert 15.0 < c_clean["h15_mm"] < 20.0


def test_active_region_flux_excludes_quiet_sun():
    rng = np.random.default_rng(7)
    step = 0.5
    pixel = step * step * 1e16

    # Pure quiet-Sun noise yields zero active-region flux.
    qs = rng.normal(0.0, 12.0, size=(120, 120))
    m_qs, _ = structure(qs, np.ones_like(qs, bool), step)
    assert m_qs["active_positive_flux_mx"] == 0.0
    assert m_qs["active_negative_flux_mx"] == 0.0
    assert m_qs["active_signed_flux_mx"] == 0.0
    assert m_qs["active_unsigned_flux_mx"] == 0.0

    # A uniform +300 G active patch recovers exact analytical flux.
    uni = np.full((60, 60), 300.0)
    m_uni, _ = structure(uni, np.ones_like(uni, bool), step)
    want = 300.0 * uni.size * pixel
    assert m_uni["active_positive_flux_mx"] == pytest.approx(want)
    assert m_uni["active_negative_flux_mx"] == 0.0
    assert m_uni["active_signed_flux_mx"] == pytest.approx(want)
    assert m_uni["active_unsigned_flux_mx"] == pytest.approx(want)

    # A buried-monopole bipole inside a realistic 160 x 160 Mm HARP box with ~18 G
    # quiet-Sun background keeps active unsigned flux invariant within 2% while
    # unthresholded ROI flux more than doubles.
    yy, xx = np.indices((320, 320))
    xc, yc = (xx - 160) * step, (yy - 160) * step
    z0, half = 5.0, 15.0
    bz = (
        1200.0
        * (z0**3)
        * (((xc - half) ** 2 + yc**2 + z0**2) ** -1.5 - ((xc + half) ** 2 + yc**2 + z0**2) ** -1.5)
    )
    bz_noisy = bz + rng.normal(0.0, 22.0, size=bz.shape)
    roi = np.ones_like(bz, bool)

    m_clean, _ = structure(bz, roi, step)
    m_noisy, _ = structure(bz_noisy, roi, step)
    assert m_noisy["active_positive_flux_mx"] + m_noisy["active_negative_flux_mx"] == pytest.approx(
        m_noisy["active_signed_flux_mx"]
    )
    assert m_noisy["active_positive_flux_mx"] - m_noisy["active_negative_flux_mx"] == pytest.approx(
        m_noisy["active_unsigned_flux_mx"]
    )
    rel_active = (
        abs(m_noisy["active_unsigned_flux_mx"] - m_clean["active_unsigned_flux_mx"])
        / m_clean["active_unsigned_flux_mx"]
    )
    assert rel_active < 0.02
    assert abs(bz_noisy).sum() > 2.0 * abs(bz).sum()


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


def test_diagnostics_controlled_vectors(request):
    """Isolate potential_field parameter extraction from the FFT solver."""
    zeros = np.zeros((4, 4), dtype=float)
    all_coords = np.nonzero(np.ones((4, 4), dtype=bool))
    step = 0.5
    pixel = step * step * 1e16

    # 1. Purely vertical +500 G, -300 G, purely horizontal 500 G, and all-zero fields.
    up = diagnostics(zeros, zeros, np.full((4, 4), 500.0), zeros, all_coords, step)
    assert up["mean_abs_bz"] == pytest.approx(500.0, abs=1e-12)
    assert up["max_b"] == pytest.approx(500.0, abs=1e-12)
    assert up["std_b"] == pytest.approx(0.0, abs=1e-12)
    assert up["positive_flux_mx"] == pytest.approx(500.0 * 16 * pixel, rel=1e-12)
    assert up["negative_flux_mx"] == 0.0
    assert up["signed_flux_mx"] == pytest.approx(up["positive_flux_mx"], rel=1e-12)
    assert up["unsigned_flux_mx"] == pytest.approx(up["positive_flux_mx"], rel=1e-12)
    assert up["flux_imbalance"] == pytest.approx(1.0, abs=1e-12)
    assert up["inclination_deg"] == pytest.approx(0.0, abs=1e-12)
    assert np.isnan(up["polarity_separation_mm"])

    down = diagnostics(zeros, zeros, np.full((4, 4), -300.0), zeros, all_coords, step)
    assert down["mean_abs_bz"] == pytest.approx(300.0, abs=1e-12)
    assert down["positive_flux_mx"] == 0.0
    assert down["negative_flux_mx"] == pytest.approx(-300.0 * 16 * pixel, rel=1e-12)
    assert down["signed_flux_mx"] == pytest.approx(down["negative_flux_mx"], rel=1e-12)
    assert down["unsigned_flux_mx"] == pytest.approx(-down["negative_flux_mx"], rel=1e-12)
    assert down["flux_imbalance"] == pytest.approx(-1.0, abs=1e-12)
    assert down["inclination_deg"] == pytest.approx(0.0, abs=1e-12)
    assert np.isnan(down["polarity_separation_mm"])

    horiz = diagnostics(
        np.full((4, 4), 300.0), np.full((4, 4), -400.0), zeros, zeros, all_coords, step
    )
    assert horiz["mean_abs_bz"] == 0.0
    assert horiz["max_b"] == pytest.approx(500.0, abs=1e-12)
    assert horiz["std_b"] == pytest.approx(0.0, abs=1e-12)
    assert horiz["unsigned_flux_mx"] == 0.0 and horiz["signed_flux_mx"] == 0.0
    assert np.isnan(horiz["flux_imbalance"]) and np.isnan(horiz["polarity_separation_mm"])
    assert horiz["inclination_deg"] == pytest.approx(90.0, abs=1e-12)

    null = diagnostics(zeros, zeros, zeros, zeros, all_coords, step)
    assert null["max_b"] == 0.0 and null["std_b"] == 0.0
    assert (
        np.isnan(null["inclination_deg"])
        and np.isnan(null["flux_imbalance"])
        and np.isnan(null["polarity_separation_mm"])
    )

    # 2. Known acute inclinations (30, 45, 60 deg) with mixed Bz sign and one zero-B pixel
    #    (zero-magnitude pixel must be excluded from inclination_deg mean).
    angles_deg = np.array([30.0, 45.0, 60.0])
    mags = np.array([200.0, 400.0, 600.0])
    signs = np.array([1.0, -1.0, 1.0])
    az_rad = np.deg2rad([20.0, 135.0, 250.0])
    bh_vec = mags * np.sin(np.deg2rad(angles_deg))
    bz_vec = signs * mags * np.cos(np.deg2rad(angles_deg))
    bx_arr = np.array(
        [
            [bh_vec[0] * np.cos(az_rad[0]), bh_vec[1] * np.cos(az_rad[1])],
            [bh_vec[2] * np.cos(az_rad[2]), 0.0],
        ]
    )
    by_arr = np.array(
        [
            [bh_vec[0] * np.sin(az_rad[0]), bh_vec[1] * np.sin(az_rad[1])],
            [bh_vec[2] * np.sin(az_rad[2]), 0.0],
        ]
    )
    bz_arr = np.array([[bz_vec[0], bz_vec[1]], [bz_vec[2], 0.0]])
    c2 = np.nonzero(np.ones((2, 2), dtype=bool))
    inc_diag = diagnostics(bx_arr, by_arr, bz_arr, np.zeros((2, 2)), c2, step)
    assert inc_diag["inclination_deg"] == pytest.approx(45.0, abs=1e-12)

    # 3. Asymmetric non-uniform bipolar vector array verified across two grid spacings
    #    (d = 0.5 Mm and d = 0.75 Mm) to test physical unit conversions and centroids.
    bx = np.array([[0.0, 30.0, 0.0, 40.0], [10.0, 0.0, 60.0, 0.0], [0.0, 20.0, 0.0, 50.0]])
    by = np.array([[40.0, 0.0, 20.0, 0.0], [0.0, 80.0, 0.0, 30.0], [10.0, 0.0, 20.0, 0.0]])
    bz = np.array(
        [[100.0, 300.0, 0.0, -100.0], [200.0, 0.0, -200.0, -300.0], [0.0, 0.0, -100.0, 150.0]]
    )
    mask = np.array(
        [[True, True, True, True], [True, False, True, True], [False, True, True, True]]
    )
    coords = np.nonzero(mask)
    max_rel = 0.0
    for d in (0.5, 0.75):
        out = diagnostics(bx, by, bz, np.zeros_like(bz), coords, d)
        yy, xx = coords
        v = bz[coords]
        h = np.sqrt(bx[coords] ** 2 + by[coords] ** 2)
        b = np.sqrt(v**2 + h**2)
        px_area_cm2 = (d * 1e8) ** 2
        pos_mx = float(v[v > 0].sum() * px_area_cm2)
        neg_mx = float(v[v < 0].sum() * px_area_cm2)
        signed_mx = pos_mx + neg_mx
        unsigned_mx = pos_mx - neg_mx
        xp = float(np.sum(xx[v > 0] * d * v[v > 0]) / np.sum(v[v > 0]))
        yp = float(np.sum(yy[v > 0] * d * v[v > 0]) / np.sum(v[v > 0]))
        xn = float(np.sum(xx[v < 0] * d * (-v[v < 0])) / np.sum(-v[v < 0]))
        yn = float(np.sum(yy[v < 0] * d * (-v[v < 0])) / np.sum(-v[v < 0]))
        expected = {
            "mean_abs_bz": float(np.mean(np.abs(v))),
            "max_b": float(np.max(b)),
            "std_b": float(np.sqrt(np.mean((b - np.mean(b)) ** 2))),
            "positive_flux_mx": pos_mx,
            "negative_flux_mx": neg_mx,
            "signed_flux_mx": signed_mx,
            "unsigned_flux_mx": unsigned_mx,
            "flux_imbalance": signed_mx / unsigned_mx,
            "inclination_deg": float(np.mean(np.degrees(np.arctan2(h[b > 0], np.abs(v[b > 0]))))),
            "polarity_separation_mm": float(np.hypot(xp - xn, yp - yn)),
        }
        for key, want in expected.items():
            rel = abs(out[key] - want) / max(abs(want), 1e-12)
            max_rel = max(max_rel, rel)
            assert out[key] == pytest.approx(want, rel=1e-12, abs=1e-12)

    request.node.user_properties.extend(
        [
            ("Maximum relative error across 10 diagnostics", float(max_rel)),
            ("Inclined test mean inclination (deg)", float(inc_diag["inclination_deg"])),
        ]
    )


def test_potential_field_fourier_diagnostics(request):
    """Verify all 10 potential_field parameters against exact Fourier modes across heights."""
    ny, nx = 64, 64
    step = 0.5
    yy, xx = np.indices((ny, nx), dtype=float)
    x_mm, y_mm = xx * step, yy * step
    lx, ly = nx * step, ny * step
    heights = [0.0, 2.0, 5.0, 10.0]

    # 1. Balanced 1D Fourier mode: Bz(x, 0) = A cos(kx x) -> |B(x, y, z)| = A exp(-k z) is uniform.
    kx_1d = 2.0 * np.pi / lx
    amp_1d = 400.0
    bz0_bal = amp_1d * np.cos(kx_1d * x_mm)
    full_coords = np.nonzero(np.ones((ny, nx), dtype=bool))
    max_rel_err = 0.0
    for h, (bx, by, bz) in zip(heights, layers(bz0_bal, step, heights, pad=False), strict=True):
        out = diagnostics(bx, by, bz, np.zeros_like(bz), full_coords, step)
        peak = amp_1d * np.exp(-kx_1d * h)
        assert out["max_b"] == pytest.approx(peak, rel=1e-11, abs=1e-11)
        assert out["std_b"] == pytest.approx(0.0, abs=1e-11)
        assert out["signed_flux_mx"] == pytest.approx(0.0, abs=1e-8 * out["unsigned_flux_mx"])
        assert out["flux_imbalance"] == pytest.approx(0.0, abs=1e-11)
        assert out["positive_flux_mx"] == pytest.approx(-out["negative_flux_mx"], rel=1e-11)

    # 2. Unbalanced oblique 2D Fourier mode: Bz(x, y, 0) = B0 + A cos(kx x + ky y)
    #    evaluated on BOTH the full periodic domain and an asymmetric restricted sub-footprint.
    kx = 2.0 * np.pi / lx
    ky = 2.0 * np.pi / ly
    k = float(np.hypot(kx, ky))
    phase = kx * x_mm + ky * y_mm
    b0, amp = 150.0, 400.0
    bz0_unbal = b0 + amp * np.cos(phase)

    sub_mask = np.zeros((ny, nx), dtype=bool)
    sub_mask[8:36, 4:40] = True
    sub_coords = np.nonzero(sub_mask)

    target_keys = (
        "mean_abs_bz",
        "max_b",
        "std_b",
        "positive_flux_mx",
        "negative_flux_mx",
        "signed_flux_mx",
        "unsigned_flux_mx",
        "flux_imbalance",
        "inclination_deg",
        "polarity_separation_mm",
    )
    full_signed = []
    sub_signed = []
    full_imbalance = []
    for h, (bx, by, bz) in zip(heights, layers(bz0_unbal, step, heights, pad=False), strict=True):
        decay_f = np.exp(-k * h)
        abx = (kx / k) * amp * np.sin(phase) * decay_f
        aby = (ky / k) * amp * np.sin(phase) * decay_f
        abz = b0 + amp * np.cos(phase) * decay_f
        for coords, collector in ((full_coords, full_signed), (sub_coords, sub_signed)):
            num = diagnostics(bx, by, bz, np.zeros_like(bz), coords, step)
            ana = diagnostics(abx, aby, abz, np.zeros_like(abz), coords, step)
            collector.append(num["signed_flux_mx"])
            if coords is full_coords:
                full_imbalance.append(num["flux_imbalance"])
            for key in target_keys:
                if np.isnan(ana[key]):
                    assert np.isnan(num[key])
                else:
                    if abs(ana[key]) > 1e-10:
                        rel = abs(num[key] - ana[key]) / abs(ana[key])
                        max_rel_err = max(max_rel_err, rel)
                    assert num[key] == pytest.approx(ana[key], rel=1e-11, abs=1e-11)

    # Full periodic domain conserves signed flux across heights (exact B0 * Lx * Ly * 1e16 Mx)
    # and transitions to unipolar (+1 imbalance, NaN separation) once A exp(-k h) < B0 (at h=10 Mm).
    want_full_signed = b0 * lx * ly * 1e16
    np.testing.assert_allclose(full_signed, want_full_signed, rtol=1e-11)
    assert full_imbalance[0] < full_imbalance[1] < full_imbalance[-1]
    assert full_imbalance[-1] == pytest.approx(1.0, abs=1e-12)
    # Restricted sub-footprint must NOT stay constant in signed flux because field lines cross walls.
    assert abs(sub_signed[-1] - sub_signed[0]) / abs(sub_signed[0]) > 0.05

    request.node.user_properties.extend(
        [
            ("Maximum Fourier diagnostic relative error", float(max_rel_err)),
            ("Full-domain imbalance at h=0 Mm", float(full_imbalance[0])),
            ("Full-domain imbalance at h=10 Mm", float(full_imbalance[-1])),
        ]
    )


def test_potential_field_buried_bipole_and_footprints(tmp_path, request):
    """Verify all 10 potential_field parameters on an asymmetric buried bipole and catalog targets."""
    step = 1.0
    ny, nx = 160, 160
    yy, xx = np.indices((ny, nx), dtype=float)
    xc, yc = (xx - nx / 2.0) * step, (yy - ny / 2.0) * step
    z0, half = 6.0, 10.0
    qp, qm = 1500.0 * z0**2, -900.0 * z0**2

    def analytic_bipole(z):
        r1 = np.sqrt((xc - half) ** 2 + yc**2 + (z + z0) ** 2)
        r2 = np.sqrt((xc + half) ** 2 + yc**2 + (z + z0) ** 2)
        bx = qp * (xc - half) / r1**3 + qm * (xc + half) / r2**3
        by = qp * yc / r1**3 + qm * yc / r2**3
        bz = qp * (z + z0) / r1**3 + qm * (z + z0) / r2**3
        return bx, by, bz

    _, _, bz0 = analytic_bipole(0.0)
    roi = (np.abs(xc) <= 30.0) & (np.abs(yc) <= 30.0)
    pos_lobe = ((xc - half) ** 2 + yc**2) <= 5.0**2
    roi_coords = np.nonzero(roi)
    pos_coords = np.nonzero(pos_lobe)

    heights = [0.0, 2.0, 5.0, 10.0]
    target_keys = (
        "mean_abs_bz",
        "max_b",
        "std_b",
        "positive_flux_mx",
        "negative_flux_mx",
        "signed_flux_mx",
        "unsigned_flux_mx",
        "flux_imbalance",
        "inclination_deg",
        "polarity_separation_mm",
    )
    max_rel_err = 0.0
    roi_signed = []
    roi_unsigned = []
    roi_sep = []
    for h, (bx, by, bz) in zip(heights, layers(bz0, step, heights, pad=True), strict=True):
        abx, aby, abz = analytic_bipole(h)
        num = diagnostics(bx, by, bz, np.zeros_like(bz), roi_coords, step)
        ana = diagnostics(abx, aby, abz, np.zeros_like(abz), roi_coords, step)
        roi_signed.append(num["signed_flux_mx"])
        roi_unsigned.append(num["unsigned_flux_mx"])
        roi_sep.append(num["polarity_separation_mm"])
        for key in target_keys:
            rel = abs(num[key] - ana[key]) / max(abs(ana[key]), 1e-12)
            max_rel_err = max(max_rel_err, rel)
            assert rel < 5e-3, f"h={h} Mm, {key}: rel={rel:.4%}"

        # Unipolar sub-footprint centred on the positive pole yields +1 imbalance and NaN separation.
        uni = diagnostics(bx, by, bz, np.zeros_like(bz), pos_coords, step)
        assert uni["flux_imbalance"] == pytest.approx(1.0, abs=1e-12)
        assert np.isnan(uni["polarity_separation_mm"])

    # Lateral flux escape reduces both signed and unsigned flux through a fixed interior footprint
    # while opposite-polarity centroids spread apart with height.
    assert roi_signed[0] > roi_signed[1] > roi_signed[2] > roi_signed[3] > 0.0
    assert roi_unsigned[0] > roi_unsigned[1] > roi_unsigned[2] > roi_unsigned[3] > 0.0
    assert roi_sep[0] < roi_sep[1] < roi_sep[2] < roi_sep[3]

    # End-to-end check across region, whole_spot and umbra footprints via Catalog.extrapolate().
    c = ssc.example(tmp_path, formats=("csv",))
    pf = c.extrapolate(
        heights_mm=[2.0, 5.0],
        columns="all",
        targets=["region", "whole_spot", "umbra"],
        device="cpu",
    ).measure()
    assert set(pf["feature"]) == {"region", "whole_spot", "umbra"}
    for _, row in pf.iterrows():
        assert row["positive_flux_mx"] + row["negative_flux_mx"] == pytest.approx(
            row["signed_flux_mx"], rel=1e-12, abs=1e-6
        )
        assert row["positive_flux_mx"] - row["negative_flux_mx"] == pytest.approx(
            row["unsigned_flux_mx"], rel=1e-12, abs=1e-6
        )
        assert row["flux_imbalance"] == pytest.approx(
            row["signed_flux_mx"] / row["unsigned_flux_mx"], rel=1e-12
        )
        assert 0.0 <= row["inclination_deg"] <= 90.0
        assert row["std_b"] >= 0.0
        assert row["max_b"] >= row["mean_b"] >= row["mean_abs_bz"] >= abs(row["mean_bz"])
    px_by_feat = pf[pf["height_mm"] == 0.0].set_index("feature")["n_pixels"]
    assert px_by_feat["region"] > px_by_feat["whole_spot"] > px_by_feat["umbra"]

    request.node.user_properties.extend(
        [
            ("Maximum buried-bipole relative error (h <= 10 Mm)", float(max_rel_err)),
            ("Bipole polarity separation at h=0 Mm (Mm)", float(roi_sep[0])),
            ("Bipole polarity separation at h=10 Mm (Mm)", float(roi_sep[-1])),
        ]
    )


def test_near_limb_remap_no_farside_foldover_and_hole_margin(tmp_path):
    import datetime

    import sunpy.map
    from astropy.io import fits

    from ssc.atmosphere import solve
    from ssc.catalog import SunspotGroup
    from ssc.potential import remap

    hdr = fits.Header(
        dict(
            CTYPE1="HPLN-TAN",
            CTYPE2="HPLT-TAN",
            CUNIT1="arcsec",
            CUNIT2="arcsec",
            CRPIX1=400.5,
            CRPIX2=400.5,
            CDELT1=0.5,
            CDELT2=0.5,
            CRVAL1=950.0,
            CRVAL2=0.0,
            CROTA2=0.0,
            DSUN_OBS=149597870700.0,
            RSUN_OBS=959.23,
            RSUN_REF=695700000.0,
            HGLN_OBS=0.0,
            HGLT_OBS=0.0,
            CRLN_OBS=0.0,
            CRLT_OBS=0.0,
            BUNIT="G",
        )
    )
    hdr["DATE-OBS"] = "2023-07-01T12:00:00"
    m = sunpy.map.Map(np.full((800, 800), 100.0, dtype=np.float32), hdr)
    spot = np.zeros((40, 40), dtype=bool)
    spot[15:25, 15:25] = True
    glimb = SunspotGroup(
        noaa=19999,
        time=datetime.datetime(2023, 7, 1, 12),
        harpnum=9999,
        regional=False,
        roi=((380, 380), (419, 419)),
        penumbra=[],
        umbra=[],
        penumbra_mask=spot,
        umbra_mask=np.zeros_like(spot),
        pixel_ids={"penumbra": spot.astype(int), "umbra": np.zeros_like(spot, int)},
        umbra_parent_ids=[],
        unsplit_ids=(1,),
        images={"continuum": m, "magnetogram": m},
    )
    from astropy import units as u

    _, roi, (yy, xx), _, _ = remap(glimb)
    assert not roi[:, -1].any()
    px = xx[roi] + 380
    py = yy[roi] + 380
    h = m.pixel_to_world(px * u.pix, py * u.pix).heliographic_stonyhurst
    b0 = m.carrington_latitude.rad
    mu = np.sin(h.lat.rad) * np.sin(b0) + np.cos(h.lat.rad) * np.cos(b0) * np.cos(
        h.lon.rad - m.heliographic_longitude.rad
    )
    assert np.isfinite(mu).all() and (mu > 0).all()

    c = ssc.example(tmp_path / "hole", formats=("csv",))
    g = c[0]
    g.images["magnetogram"].data[48, 49] = np.nan
    tables, _, _ = solve(
        g, ssc.PotentialField(heights_mm=(1, 2, 30), targets=("region",), device="cpu")
    )
    by_h = {row["height_mm"]: row["quality_flags"] for row in tables["potential_field"]}
    assert "incomplete_boundary" in by_h[1.0] and "partial_context" in by_h[1.0]
    assert "limited_context" not in by_h[1.0]
    assert "limited_context" not in by_h[2.0]
    assert "limited_context" in by_h[30.0]
