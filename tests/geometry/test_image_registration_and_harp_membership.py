"""Independent geometric fixtures. No checkpoint or JSOC connection required."""

from datetime import datetime
from types import SimpleNamespace

import numpy as np
import pytest
from astropy.wcs import WCS

from ssc import pipeline
from ssc.alignment import AlignmentError, _aligned_bitmap, align_harp, verify_pair
from ssc.observation import HarpPatch, Observation


def image(dx=0.0, angle=0.0, scale=1.0):
    w = WCS(naxis=2)
    w.wcs.ctype = ["HPLN-TAN", "HPLT-TAN"]
    w.wcs.crpix = [6 + dx, 5]
    c, s = np.cos(angle), np.sin(angle)
    w.wcs.cd = np.array([[c, -s], [s, c]]) * scale / 3600
    m = SimpleNamespace(wcs=w, data=np.ones((9, 11)))
    m.submap = lambda **kwargs: SimpleNamespace(data=np.ones((2, 3)))
    return m


def patch():
    return HarpPatch(
        12345,
        1,
        datetime(2023, 7, 1),
        (2, 1),
        (4, 2),
        np.array([[2, 1, 0], [33, 34, 35]]),
        180.0,
        dict(
            IMCRPIX1=6.0,
            IMCRPIX2=5.0,
            IMCRVAL1=0.0,
            IMCRVAL2=0.0,
            CRVAL1=3.0,
            CRVAL2=3.0,
            CDELT1=1.0,
            CDELT2=1.0,
            CROTA2=180.0,
        ),
    )


@pytest.mark.parametrize(
    "other",
    [image(dx=0.6), image(angle=0.2), image(scale=1.2)],
    ids=[
        "translation_0.6px",
        "rotation_0.2rad",
        "pixel_scale_1.2",
    ],
)
def test_misregistration(other):
    with pytest.raises(AlignmentError):
        verify_pair(image(), other)


def test_fractional_shift(request):
    request.node.user_properties.append(
        ("Measured offset (px)", float(verify_pair(image(), image(dx=0.25))))
    )
    assert verify_pair(image(), image(dx=0.25)) == pytest.approx(0.25)


def test_flip_inclusive_bounds_and_categories(request):
    h = patch()
    lo, hi, mask, error = align_harp(h, image())
    assert tuple(lo) == (6, 6) and tuple(hi) == (8, 7)
    request.node.user_properties.append(("Alignment error (px)", float(error)))
    assert error < 1e-6
    np.testing.assert_array_equal(mask, [[False, True, True], [False, False, False]])


def test_quarter_turn():
    h = patch()
    h.geometry.update(CROTA2=90.0, CRVAL1=3.0, CRVAL2=-3.0)
    lo, hi, mask, _ = align_harp(h, image())
    assert tuple(lo) == (7, 1) and tuple(hi) == (8, 3)
    np.testing.assert_array_equal(mask, [[True, False], [True, False], [False, False]])


@pytest.mark.parametrize(
    "change",
    [dict(CRVAL1=4.0), dict(IMCRPIX2=None)],
    ids=[
        "inconsistent_CRVAL1",
        "missing_IMCRPIX2",
    ],
)
def test_bad_origin(change):
    h = patch()
    h.geometry.update(change)
    with pytest.raises(AlignmentError):
        align_harp(h, image())


def test_pipeline(monkeypatch, tmp_path):
    import json

    h = patch()
    obs = Observation(h.time, None, None, [h])
    obs.prepared = lambda: (image(), image())
    monkeypatch.setattr(pipeline, "load_model", lambda device: object())
    monkeypatch.setattr(
        pipeline, "predict_full_disk", lambda data, **kw: (data > 0, data, {"architecture": "stub"})
    )
    catalog = pipeline.contour(obs, strict=True)
    assert catalog[0].whole_spot_mask.sum() == 2
    catalog.save(tmp_path, formats=())
    info = json.loads((tmp_path / "catalog_metadata.json").read_text())
    assert info["model"]["alignment"][0]["harps"][0]["status"] == "processed"
    assert info["model"]["harp_member_codes"] == [33, 34]
    obs.prepared = lambda: (image(), image(dx=1))
    with pytest.raises(AlignmentError):
        pipeline.contour(obs, strict=True)
    assert len(pipeline.contour(obs)) == 0


def test_external_field_does_not_duplicate_a_neighbouring_spot():
    from dataclasses import replace

    h = patch()
    other = replace(h, harpnum=2, noaa=12346, bitmap=np.full_like(h.bitmap, 2))
    obs = Observation(h.time, None, None, [h, other])
    obs.prepared = lambda: (image(), image())

    def predict(data, **kwargs):
        return data > 0, None, {}

    groups, info = pipeline._contour_one(obs, None, "cpu", True, predictor=predict)
    assert [g.whole_spot_mask.sum() for g in groups] == [2, 0]
    assert not any(g.overlap for g in groups)
    alignment = info["alignment"]
    assert alignment["shared_spot_pixels"] == [{"harps": [2, 1], "pixels": 0}]
    assert alignment["harps"][1]["status"] == "no_members"
    assert [record["member_pixels"] for record in alignment["harps"]] == [2, 0]


def test_yolo_coverage_uses_membership_after_rotation():
    from ssc.yolo_check import match_groups

    h, c = patch(), image()
    lo, _, mask, _ = align_harp(h, c)
    # One-pixel detector boxes on codes 2, 33 and 34, using top-down PNG rows.
    boxes = [[x, y, x + 1, y + 1, "A", 0.9] for x, y in ((8, 1), (8, 2), (7, 2))]
    report = match_groups(boxes, [(h.noaa, *lo, mask)], c.data.shape)
    assert [r["box_xyxy"] for r in report["missing"]] == [boxes[0][:4]]


@pytest.fixture(scope="module")
def full_hmi():
    """Set SSC_TEST_DATA to the directory with one matched HMI triplet."""
    import os
    from pathlib import Path

    if not os.getenv("SSC_TEST_DATA"):
        pytest.skip("optional full-resolution data")
    root = Path(os.environ["SSC_TEST_DATA"])
    continuum = sorted(root.rglob("*.continuum.fits"))
    fields = sorted(root.rglob("*.magnetogram.fits"))
    harps = sorted(root.rglob("*.bitmap.fits"))
    assert len(continuum) == len(fields) == 1 and harps, (
        "SSC_TEST_DATA must contain a single matched HMI slot"
    )
    obs = Observation.from_files(continuum[0], fields[0], harps)
    return root, obs, obs.prepared()


@pytest.mark.external_hmi
def test_real_hmi(full_hmi, request):
    _, obs, (c, m) = full_hmi
    assert c.data.shape == (4096, 4096)
    request.node.user_properties.extend(
        [("Registration error (px, limit 0.5)", float(verify_pair(c, m)))]
    )
    assert verify_pair(c, m) <= 0.5
    from ssc.validation import compare_area

    # Five HMI disk positions including a high latitude and a location
    # far from the central meridian. Compare sums on common valid pixels.
    for bottom_left in ((2032, 2032), (2032, 3032), (3032, 3032), (2032, 3760), (3760, 2032)):
        comparison = compare_area(c, bottom_left, (32, 32))
        request.node.user_properties.append(
            (f"Relative area residual at {bottom_left}", float(comparison["relative_difference"]))
        )
        assert comparison["valid_pixels"] == 1024
        assert abs(comparison["relative_difference"]) < 1e-4
    assert obs.harps
    for h in obs.harps:
        lo, hi, mask, error = align_harp(h, c)
        assert error <= 0.5
        assert mask.shape == tuple((hi - lo + 1)[::-1])
        assert mask.any() == np.isin(h.bitmap, (33, 34)).any()


@pytest.mark.external_hmi
def test_raw_slot_matches_offline_fixture_and_magnetic_reference(full_hmi, request):
    """Validate the derived fixture and both field paths against the original FITS."""
    import json
    from pathlib import Path

    from astropy import units as u
    from build_hmi_fixture import digest, inputs

    from ssc.preprocess import los_to_bz, prepare_map

    root, obs, (continuum, global_field) = full_hmi
    directory = Path(__file__).resolve().parents[1] / "data"
    info = json.loads((directory / "hmi-20230701.json").read_text(encoding="utf-8"))
    if obs.time.isoformat() != info["observed_utc"]:
        pytest.skip("Fixture regeneration requires the 1 July 2023 reference observation")
    # Apply the same reference policy for direct pytest and either runner mode.
    from ssc.verification.acquisition import Acquisition

    comparison = getattr(request.config, "ssc_acquisition", None) or Acquisition("local", root)
    state, message = comparison.check("science")
    if state != "passed":
        pytest.fail(message)
    request.node.user_properties.append(("Byte-identical files out of 19", comparison.matches))
    if comparison.matches != 19:
        pytest.skip("Exact archive unavailable")
    assert sorted(digest(p) for p in inputs(root)) == sorted(f["sha256"] for f in info["files"])
    los = prepare_map(obs.magnetogram, "magnetogram", radial=False)
    assert len(obs.harps) == 17
    tested = set()
    members = np.zeros(continuum.data.shape, dtype=bool)
    with np.load(directory / "hmi-20230701.npz", allow_pickle=False) as saved:
        for h in obs.harps:
            lo, hi, mask, err = align_harp(h, continuum)
            key = str(h.harpnum)
            bounds = info["harps"][key]
            assert lo.tolist() == bounds["lo"] and hi.tolist() == bounds["hi"]
            assert err < 0.000055 and h.noaa == bounds["noaa"]
            if not h.is_numbered:
                continue
            tested.add(key)
            box = np.s_[lo[1] : hi[1] + 1, lo[0] : hi[0] + 1]
            finite = np.isfinite(continuum.data[box])
            # The frozen area benchmark used the pre-dev10 selection. Check it
            # separately from the current membership rule on the same grid.
            _, _, codes, _ = _aligned_bitmap(h, continuum)
            np.testing.assert_array_equal(codes > 1, (saved[key] & 1) != 0)
            np.testing.assert_array_equal((codes > 1) & finite, (saved[key] & 2) != 0)
            np.testing.assert_array_equal(mask, (codes == 33) | (codes == 34))
            assert not (members[box] & mask).any()
            members[box] |= mask
            if h.harpnum == 9762:
                assert (codes == 2).sum() == 1142 and not mask.any()
            cutout = los.submap(lo * u.pix, top_right=hi * u.pix)
            regional = los_to_bz(cutout, parent=los, origin=lo).data
            np.testing.assert_allclose(
                regional, global_field.data[box], atol=1e-7, rtol=1e-9, equal_nan=True
            )
            # Field strength and patch membership are independent categories.
            medians = []
            for classes in ((2, 34), (1, 33)):
                selected = np.isin(codes, classes)
                field = np.abs(regional[selected & np.isfinite(regional)])
                assert field.size
                medians.append(np.median(field))
            assert medians[0] > medians[1]
        assert tested == set(saved.files) and len(tested) == 10
        request.node.user_properties.extend(
            [("Numbered HARPs", len(tested)), ("Aligned member pixels", int(members.sum()))]
        )
        assert members.sum() == 441163


@pytest.mark.external_hmi
def test_real_hmi_potential(full_hmi, request):
    """Use the most central numbered patch. No spot masks or network needed."""
    from types import SimpleNamespace

    from ssc.atmosphere import solve
    from ssc.potential import PotentialField

    _, obs, (c, m) = full_hmi
    patches = []
    for h in obs.harps:
        if h.is_numbered:
            lo, hi, mask, _ = align_harp(h, c)
            patches.append(
                (
                    np.linalg.norm((lo + hi) / 2 - 2048),
                    SimpleNamespace(
                        roi=(lo, hi),
                        shape=mask.shape,
                        images={"magnetogram": m},
                        regional=False,
                        overlap=False,
                        time=obs.time,
                        noaa=h.noaa,
                        harpnum=h.harpnum,
                    ),
                )
            )
    group = min(patches, key=lambda item: item[0])[1]
    rows, _, _ = solve(
        group, PotentialField(device="cpu", targets=["region"], heights_mm=[0, 2, 10])
    )
    request.node.user_properties.extend(
        [
            ("Valid fraction", float(rows["magnetic_structure"][0]["valid_fraction"])),
            ("Modelled heights", len(rows["potential_field"])),
        ]
    )
    assert rows["magnetic_structure"][0]["valid_fraction"] > 0.99
    assert len(rows["potential_field"]) == 3
    assert all(row["mean_b"] > 0 for row in rows["potential_field"])


@pytest.mark.external_hmi
def test_peak_screen_on_real_intensities_with_proxy_outer_masks(full_hmi, request):
    """Stress the split on the reference HMI frame without using trained weights.

    The intensity proxy is limited to this test. It supplies varied real
    foreground distributions, never a truth mask or an inference fallback.
    """
    from ssc.detect import components, disk_maximum, separate_umbrae

    _, obs, (image, _) = full_hmi
    scale = disk_maximum(image.data)
    quiet = np.nanmedian(image.data)
    split_count = unsplit_count = 0
    for patch in obs.harps:
        if not patch.is_numbered:
            continue
        a, b, bitmap, _ = align_harp(patch, image)
        cut = image.data[a[1] : b[1] + 1, a[0] : b[0] + 1]
        _, labels = components(bitmap & np.isfinite(cut) & (cut < 0.9 * quiet))
        _, cores, parents, unsplit = separate_umbrae(cut, labels, scale)
        assert not ((cores > 0) & (labels == 0)).any()
        assert set(parents).isdisjoint(unsplit)
        assert len(set(parents)) + len(unsplit) == labels.max()
        for parent in set(parents):
            mask = labels == parent
            assert np.mean(cut[mask & (cores > 0)]) < np.mean(cut[mask & (cores == 0)])
        split_count += len(set(parents))
        unsplit_count += len(unsplit)
    request.node.user_properties.extend(
        [("Split proxy masks", int(split_count)), ("Unsplit proxy masks", int(unsplit_count))]
    )
    assert split_count > 0 and unsplit_count > 0
