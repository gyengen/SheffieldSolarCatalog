"""Reference comparisons and invariants, independent of the trained weights."""

import numpy as np
import pytest

from ssc import _morphsnakes, neural
from ssc.example import _run_example
from ssc.measure import quadrilaterals
from ssc.validation import compare_masks, compare_umbrae


def test_spherical_geometry_wrap_and_latitude():
    lat, lon = np.mgrid[0:2, 179:181]
    equator = quadrilaterals(lat, lon)
    np.testing.assert_allclose(equator, quadrilaterals(lat, (lon + 180) % 360 - 180), atol=1e-10)
    assert equator.item() == pytest.approx(1, rel=1e-4)
    high = quadrilaterals(lat + 59.5, lon)
    assert high.item() == pytest.approx(0.5, rel=2e-4)
    lat = lat.astype(float)
    lat[0, 0] = np.nan
    assert np.isnan(quadrilaterals(lat, lon)).all()


def test_refinement_and_areas(tmp_path):
    index = _run_example(tmp_path, ("sqlite",), True, None, ["standard", "crowded", "overlap"])
    group = index[0]
    assert compare_umbrae(group)["legacy_morphacwe"]["iou"] == 1.0
    assert compare_masks(group.whole_spot_mask, group.umbra_mask)["changed_pixels"] == 588
    table = group.measure()
    for area in ("area_msh", "spherical_area_msh"):
        assert table[area].iloc[0] == pytest.approx(table[area].iloc[1:3].sum())
    assert compare_umbrae(index[1])["legacy_morphacwe"]["actual_components"] > 1
    assert index.summary()["whole_spots"] > 3


def test_fixed_point_matches_all_iterations():
    rng = np.random.default_rng(33)
    for image in (rng.random((30, 30)), np.zeros((30, 30))):
        u = rng.random((30, 30)) > 0.5
        original = u.copy()
        for _ in range(100):
            if u.all() or not u.any():
                break
            diff = (image - image[u].mean()) ** 2 - (image - image[~u].mean()) ** 2
            slope = sum(np.abs(np.gradient(u.astype(float))))
            u = np.where(slope * diff == 0, u, diff < 0)
        np.testing.assert_array_equal(_morphsnakes.evolve(image, original, 100, 0, 1.0, 1.0), u)


@pytest.mark.torch
@pytest.mark.parametrize("device", ["cpu", pytest.param("cuda", marks=pytest.mark.cuda)])
def test_blend_against_reference(monkeypatch, tmp_path, device, request):
    torch = pytest.importorskip("torch")
    if device == "cuda" and not torch.cuda.is_available():
        pytest.skip("CUDA hardware unavailable")
    shape = (32, 32)
    for k, v in dict(INPUT_SHAPE=shape, TILE_SIZE=16, STRIDE=16, OVERLAP_SIZE=8, OVERLAP=4).items():
        monkeypatch.setattr(neural, k, v)

    class Tile:
        def __call__(self, x):
            return x * 0.75 + x[:, :, :1, :1] * 0.25

    model = Tile()
    raw = np.random.default_rng(1).random(shape, dtype=np.float32)
    data = neural._normalise(raw)
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, 8, dtype=np.float32))
    num = np.zeros(shape, np.float32)
    den = np.zeros_like(num)
    maximum = np.zeros_like(num)
    for a in (0, 12):
        for b in (0, 12):
            box = np.s_[a : a + 20, b : b + 20]
            y, x = np.ones(20, np.float32), np.ones(20, np.float32)
            if a:
                y[:8] = ramp
            else:
                y[-8:] = ramp[::-1]
            if b:
                x[:8] = ramp
            else:
                x[-8:] = ramp[::-1]
            w = y[:, None] * x[None, :]
            tile = data[box] * 0.75 + data[a, b] * 0.25
            maximum[box] = np.maximum(maximum[box], tile)
            num[box] += tile * w
            den[box] += w
    reference = np.flipud(num / den)
    checkpoint = tmp_path / "dummy"
    checkpoint.write_bytes(b"dummy")
    loaded = (model, device, checkpoint)
    actual, probs, info = neural.predict_full_disk(raw, loaded_model=loaded)
    request.node.user_properties.extend(
        [
            ("Maximum probability error", float(np.abs(probs - reference).max())),
            ("Mask disagreement (px)", int(np.count_nonzero(actual != (reference > 0.5)))),
        ]
    )
    np.testing.assert_allclose(probs, reference, atol=1e-7 if device == "cpu" else 1e-6, rtol=0)
    np.testing.assert_array_equal(actual, reference > 0.5)
    assert (np.flipud(maximum) > 0.5).sum() > actual.sum()
    mask, p, _ = neural.predict_full_disk(raw, loaded_model=loaded, return_probabilities=False)
    assert p is None and info["accumulator"] == device
    np.testing.assert_array_equal(mask, actual)
    neural.clear_model_cache()


def test_checkpoint_download_mock(tmp_path, monkeypatch):
    import hashlib
    from io import BytesIO

    path = tmp_path / "model"
    monkeypatch.setenv("SSC_UNET_CHECKPOINT", str(path))
    monkeypatch.setenv("SSC_UNET_MODEL_URL", "https://host.invalid/model")
    monkeypatch.setenv("SSC_UNET_MODEL_SHA256", "f" * 64)
    monkeypatch.setattr(neural, "urlopen", lambda *a, **k: BytesIO(b"test"))
    with pytest.raises(ValueError, match="SHA-256"):
        neural.ensure_checkpoint()
    assert not list(tmp_path.iterdir())
    monkeypatch.setenv("SSC_UNET_MODEL_SHA256", hashlib.sha256(b"test").hexdigest())
    assert neural.ensure_checkpoint().read_bytes() == b"test"


@pytest.mark.torch
def test_unet_cpu_forward_without_weights(request):
    torch = pytest.importorskip("torch")
    _, factory = neural._torch_model_class()
    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        with torch.random.fork_rng(devices=[]), torch.inference_mode():
            torch.manual_seed(5)
            model = factory().eval()
            sample = torch.linspace(0, 1, 32 * 32).reshape(1, 1, 32, 32)
            prediction = model(sample)
            request.node.user_properties.extend(
                [
                    ("Minimum probability", float(prediction.min())),
                    ("Maximum probability", float(prediction.max())),
                ]
            )
            assert prediction.shape == sample.shape
            assert bool(torch.isfinite(prediction).all())
            assert prediction.min() >= 0 and prediction.max() <= 1
    finally:
        torch.set_num_threads(threads)


def test_normalise_soft_umbra_floor_preserves_offdisk_and_bright_pixels():
    raw = np.full((8, 8), 50000.0, dtype=np.float32)
    raw[0, :] = np.nan  # off-disc background
    raw[1, 0] = 60000.0  # bright peak sets hi
    raw[2, 0] = 40000.0  # penumbra (>= 0.35 I_qs)
    raw[2, 1] = 20000.0  # bright umbra (>= 0.35 I_qs)
    raw[3, 0] = 17500.0  # exact knee (0.35 I_qs)
    raw[3, 1] = 8750.0  # mid deep umbra (0.175 I_qs -> 0.30 I_qs)
    raw[3, 2] = 2500.0  # extreme dark umbra (0.05 I_qs)
    raw[3, 3] = 0.0  # zero-intensity on-disc pixel -> exact floor (0.25 I_qs)
    snapshot = raw.copy()

    normalised = np.flipud(neural._normalise(raw))

    # Original continuum array is untouched for downstream K-means and photometry.
    np.testing.assert_array_equal(raw, snapshot)
    # Off-disc NaN stays strictly zero.
    assert np.all(normalised[0, :] == 0.0)
    # Pixels at or above the 0.35 I_qs knee match direct [0, hi] 8-bit scaling.
    for coord, expected in (
        ((1, 0), 1.0),
        ((2, 0), round((40000.0 / 60000.0) * 255.0) / 255.0),
        ((2, 1), round((20000.0 / 60000.0) * 255.0) / 255.0),
        ((3, 0), round((17500.0 / 60000.0) * 255.0) / 255.0),
    ):
        assert normalised[coord] == pytest.approx(expected, abs=1e-6)
    # Deep on-disc umbral pixels are lifted monotonically into [0.25 I_qs, 0.35 I_qs].
    floor_val = round((12500.0 / 60000.0) * 255.0) / 255.0
    mid_val = round((15000.0 / 60000.0) * 255.0) / 255.0
    assert normalised[3, 3] == pytest.approx(floor_val, abs=1e-6)
    assert normalised[3, 1] == pytest.approx(mid_val, abs=1e-6)
    assert 0.0 < normalised[3, 3] < normalised[3, 2] < normalised[3, 1] < normalised[3, 0]


def test_nn_probability_diagnostics(tmp_path, request):
    from ssc.measure import measure_group
    from ssc.metrics import morphology

    def four_connected_inner_boundary(mask):
        """Independent 4-connected inner boundary without calling binary_erosion."""
        padded = np.pad(mask.astype(bool), 1, constant_values=False)
        interior = (
            padded[1:-1, 1:-1]
            & padded[:-2, 1:-1]
            & padded[2:, 1:-1]
            & padded[1:-1, :-2]
            & padded[1:-1, 2:]
        )
        return mask & ~interior

    # 1. Non-rectangular mask with an interior hole inside a larger probability map.
    #    Distinguishes 4-connected inner boundary pixels from diagonal-only interior corners
    #    and ensures outside-mask probabilities never leak into either diagnostic.
    probs = np.full((12, 12), 0.05, dtype=float)
    mask_full = np.zeros((12, 12), dtype=bool)
    mask_full[2:9, 2:9] = True  # 7x7 square
    mask_full[5, 5] = False  # 1-pixel interior hole
    box = (slice(2, 9), slice(2, 9))
    mask = mask_full[box]
    ref_bnd = four_connected_inner_boundary(mask)
    ref_int = mask & ~ref_bnd

    # Diagonal neighbour of the (3, 3) hole inside the 7x7 box is (2, 2): strictly interior
    # under 4-connectivity (would be boundary under 8-connectivity).
    assert ref_int[2, 2] and not ref_bnd[2, 2]

    sub_probs = np.full(mask.shape, 0.05, dtype=float)
    sub_probs[ref_int] = 0.94
    sub_probs[ref_bnd] = 0.62
    # Give the 4-connected hole rim a distinct probability from the outer rim.
    hole_rim = np.zeros_like(mask)
    hole_rim[2, 3] = hole_rim[4, 3] = hole_rim[3, 2] = hole_rim[3, 4] = True
    assert np.all(ref_bnd[hole_rim])
    sub_probs[hole_rim] = 0.44
    probs[box] = sub_probs

    proxy = type(
        "_Group",
        (),
        {"shape": probs.shape, "probabilities": probs, "umbra_parent_ids": [1]},
    )()
    diag = morphology(proxy, box, mask, (5.0, 5.0), "whole_spot", 1)
    want_mean = float(sub_probs[mask].mean())
    want_bnd = float(sub_probs[ref_bnd].mean())
    assert diag["nn_mean_probability"] == pytest.approx(want_mean, abs=1e-12)
    assert diag["nn_boundary_probability"] == pytest.approx(want_bnd, abs=1e-12)

    # 2. All-boundary thin strip (1-pixel tall): every pixel is a 4-connected boundary pixel.
    strip_probs = np.array([[0.2, 0.6, 0.8, 0.9, 0.5]])
    strip_mask = np.ones((1, 5), dtype=bool)
    strip_proxy = type(
        "_Group",
        (),
        {"shape": strip_probs.shape, "probabilities": strip_probs, "umbra_parent_ids": []},
    )()
    strip_diag = morphology(
        strip_proxy, (slice(0, 1), slice(0, 5)), strip_mask, (2.0, 0.0), "whole_spot", 1
    )
    assert strip_diag["nn_mean_probability"] == pytest.approx(0.6, abs=1e-12)
    assert strip_diag["nn_boundary_probability"] == pytest.approx(0.6, abs=1e-12)

    # 3. Absent probability map leaves both diagnostics omitted (not fabricated as zero).
    none_proxy = type(
        "_Group",
        (),
        {"shape": probs.shape, "probabilities": None, "umbra_parent_ids": [1]},
    )()
    none_diag = morphology(none_proxy, box, mask, (5.0, 5.0), "whole_spot", 1)
    assert "nn_mean_probability" not in none_diag and "nn_boundary_probability" not in none_diag

    # 4. End-to-end propagation through measure_group() on a controlled synthetic group.
    index = _run_example(tmp_path, ("csv",), False, None, ["standard"])
    group = index[0]
    yy, xx = np.indices(group.shape, dtype=float)
    ctrl_prob = np.clip(0.2 + 0.7 * (xx / max(group.shape[1] - 1, 1)), 0.0, 1.0)
    group.probabilities = ctrl_prob
    rows = measure_group(group)
    e2e_errs = []
    for feat in ("whole_spot", "umbra", "penumbra_only"):
        f_mask = group.label_mask(feat) == 1
        ys, xs = np.nonzero(f_mask)
        f_box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        local = f_mask[f_box]
        local_p = ctrl_prob[f_box]
        exp_mean = float(local_p[local].mean())
        exp_bnd = float(local_p[four_connected_inner_boundary(local)].mean())
        row = next(r for r in rows if r["obs_type"] == "continuum" and r["feature"] == feat)
        e2e_errs.extend(
            [
                abs(row["nn_mean_probability"] - exp_mean),
                abs(row["nn_boundary_probability"] - exp_bnd),
            ]
        )
        assert row["nn_mean_probability"] == pytest.approx(exp_mean, abs=1e-12)
        assert row["nn_boundary_probability"] == pytest.approx(exp_bnd, abs=1e-12)

    max_err = max(
        abs(diag["nn_mean_probability"] - want_mean),
        abs(diag["nn_boundary_probability"] - want_bnd),
        *e2e_errs,
    )
    request.node.user_properties.extend(
        [
            ("Maximum probability diagnostic error", float(max_err)),
            ("Controlled mask mean probability", float(diag["nn_mean_probability"])),
            ("Controlled mask boundary probability", float(diag["nn_boundary_probability"])),
        ]
    )

