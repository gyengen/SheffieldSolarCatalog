"""Fixed inner segmentation, independent labels and position checks."""

import json

import numpy as np
import pytest
from astropy.io import fits

import ssc
from ssc import detect
from ssc.example import _run_example
from ssc.measure import spot_coordinates
from ssc.validation import compare_masks, compare_umbrae


def test_exact_two_means_matches_brute_force():
    rng = np.random.default_rng(744)
    for size in (2, 10, 30, 250):
        data = rng.integers(0, 256, size)

        def error(limit, data=data):
            return sum(
                ((block - block.mean()) ** 2).sum()
                for block in (data[data <= limit], data[data > limit])
            )

        limit = detect._two_means(data)
        assert error(limit) == pytest.approx(min(map(error, np.unique(data)[:-1])))
    # Same cost on either side of the central level.
    assert detect._two_means(np.array([0, 0, 1, 1, 2, 2])) == 0
    with pytest.raises(ValueError):
        detect._two_means(np.array([5, 5, 5]))


@pytest.mark.parametrize(
    "dark,count,expected",
    [(85.01, 10, 0), (85, 2, 2), (85, 10, 10), (0, 10, 10)],
    ids=["below_contrast", "two_pixel_core", "at_contrast", "maximum_contrast"],
)
def test_screen_inclusive_limits(dark, count, expected, request):
    data = np.full((5, 10), 100.0)
    data.flat[:count] = dark
    mask, _ = detect.find_umbrae(data, np.ones_like(data, bool))
    for scale in (0.25, 1024):
        scaled, _ = detect.find_umbrae(data * scale, np.ones_like(data, bool))
        np.testing.assert_array_equal(scaled, mask)
    request.node.user_properties.append(("Detected umbral pixels", int(mask.sum())))
    request.node.user_properties.append(("Expected umbral pixels", int(expected)))
    assert mask.sum() == expected
    assert (data[mask] < 100).all()


def test_invalid_and_uniform_rejection():
    labels = np.ones((4, 6), dtype=np.int32)
    for data in (labels * 10, labels * 0, np.arange(-23, 1).reshape(labels.shape)):
        assert detect.separate_umbrae(data, labels)[-1] == (1,)
    assert not detect.find_umbrae(np.full((4, 6), np.nan), np.ones((4, 6)))[0].any()
    with pytest.raises(ValueError, match="matching"):
        detect.find_umbrae(data, labels.T)


def test_multiple_cores_different_parents_and_background():
    image = np.full((39, 80), 255.0)
    outer = np.zeros_like(image, bool)
    outer[1:30, 0:30] = True
    outer[4:38, 40:68] = True
    image[outer] = 165
    truth = np.zeros_like(outer)
    truth[1:10, :6] = True
    truth[15:25, 15:26] = True
    truth[20:35, 50:60] = True
    image[truth] = 27
    image[4, 4] = np.nan
    truth[4, 4] = False
    _, labels = detect.components(outer & np.isfinite(image))
    for value in (0, 255, np.nan):
        image[~outer] = value
        _, cores, parents, unsplit = detect.separate_umbrae(image, labels, 255)
        np.testing.assert_array_equal(cores > 0, truth)
        assert parents == [1, 1, 2]
        assert unsplit == ()


def test_rejected_components_do_not_gain_false_penumbrae(tmp_path):
    c = _run_example(tmp_path, ("sqlite", "fits"), True, None, ["unsplit"], columns="all")
    g = ssc.open_catalog(tmp_path)[0]
    assert g.unsplit_ids == (1,)
    assert not g.umbra_mask.any() and not g.penumbra_only_mask.any()
    rows = c.measure()
    assert len(rows) == 2 and set(rows.feature) == {"whole_spot"}
    assert rows.umbra_fraction.isna().all()
    assert all("unsplit" in flag for flag in rows.quality_flags)
    assert c.summary()["whole_spots"] == 1 and c.summary()["umbrae"] == 0
    for p in (p for p in c.files if p.suffix == ".fits"):
        with fits.open(p) as hdus:
            assert hdus[0].header["NUNSPLIT"] == 1
            assert hdus[0].header["UMBMETH"] == "K-means"
            assert hdus["WHOLE_SPOT"].data.sum() == 697
            assert not hdus["PENUMBRA_ONLY"].data.any()
    manifest = json.loads((tmp_path / "catalog_metadata.json").read_text())
    assert manifest["detections"] == {"whole_spots": 1, "unsplit": 1, "umbrae": 0}
    assert manifest["observations"][0]["alignment"]["harps"][0]["unsplit_spot_ids"] == [1]


def test_against_generated_circle_and_previous_algorithm(tmp_path, request):
    group = ssc.example(tmp_path, formats=("csv",))[0]
    x0, y0 = group.roi[0]
    y, x = np.indices(group.shape)
    # The analytic radius is part of the input generator. No intensity
    # threshold or segmented output is used to construct the truth mask.
    expected = (x + x0 - 48) ** 2 + (y + y0 - 48) ** 2 < 36
    report = compare_umbrae(group, expected)
    request.node.user_properties.extend(
        [
            ("Dice", float(report["reference"]["dice"])),
            ("IoU", float(report["reference"]["iou"])),
            ("Expected pixels", float(expected.sum())),
        ]
    )
    assert report["reference"]["dice"] == 1 and report["reference"]["iou"] == 1
    assert report["reference"]["actual_components"] == 1
    assert report["legacy_vs_reference"]["iou"] == 1
    assert expected.sum() == 109
    np.testing.assert_array_equal(group.penumbra_only_mask | expected, group.whole_spot_mask)


def test_metrics_handle_missing_and_false_pixels():
    r = compare_masks([[0, 1, 1, 1]], [[1, 1, 0, 0]])
    assert (r["precision"], r["recall"], r["dice"], r["iou"]) == (1 / 3, 1 / 2, 2 / 5, 1 / 4)
    empty = compare_masks([[0]], [[0]])
    assert empty["precision"] is None and empty["recall"] is None
    with pytest.raises(ValueError, match="binary"):
        compare_masks([[True]], [[np.nan]])
    with pytest.raises(ValueError, match="differ"):
        compare_masks([[True]], [[1, 0]])


def test_reference_pixel_and_longitude_wrap(tmp_path, request):
    image = ssc.example(tmp_path, formats=("csv",))[0].images["continuum"]
    image.meta["crln_obs"] = 359.99
    # FITS CRPIX=48.5, centred between pixels 47 and 48 in zero-based arrays.
    centre = spot_coordinates(image, (47, 47), np.ones((2, 2), bool))
    assert centre["x_arcsec"] == pytest.approx(0, abs=1e-8)
    assert centre["y_arcsec"] == pytest.approx(0, abs=1e-8)
    assert centre["lat_deg"] == pytest.approx(3, abs=1e-7)
    assert centre["lon_deg"] == pytest.approx(359.99, abs=1e-7)
    off = spot_coordinates(image, (48, 47), np.ones((2, 2), bool))
    request.node.user_properties.extend(
        [
            ("Reference latitude (deg)", float(centre["lat_deg"])),
            ("Reference longitude (deg)", float(centre["lon_deg"])),
            ("Wrapped longitude (deg)", float(off["lon_deg"])),
        ]
    )
    assert off["x_arcsec"] == pytest.approx(0.5, abs=1e-8)
    assert off["y_arcsec"] == pytest.approx(0, abs=1e-8)
    assert 0 < off["lon_deg"] < 0.1
    assert off["lcm_deg"] == pytest.approx(off["lon_deg"] + 0.01, abs=1e-8)

    # Nonzero observer Stonyhurst longitude (SDO parallax): disc centre sits at
    # Stonyhurst longitude HGLN_OBS, so its Carrington longitude remains CRLN_OBS.
    image.meta["hgln_obs"] = 0.015
    parallax = spot_coordinates(image, (47, 47), np.ones((2, 2), bool))
    assert parallax["lcm_deg"] == pytest.approx(0.015, abs=1e-7)
    assert parallax["lon_deg"] == pytest.approx(359.99, abs=1e-7)

    # Verify agreement with SunPy's HeliographicCarrington on the real 1 July 2023 HMI WCS.
    import json
    from pathlib import Path

    import sunpy.map
    from astropy import units as u
    from sunpy.coordinates import HeliographicCarrington

    hmi_meta = json.loads(
        (Path(__file__).resolve().parents[1] / "data/hmi-20230701.json").read_text(encoding="utf-8")
    )
    hmi = sunpy.map.Map(
        np.broadcast_to(np.uint8(0), tuple(hmi_meta["shape"])), hmi_meta["continuum_wcs"].copy()
    )
    hmi_spot = spot_coordinates(hmi, (2500, 2200), np.ones((1, 1), bool))
    expected_lon = (
        hmi.pixel_to_world(2500 * u.pix, 2200 * u.pix)
        .transform_to(HeliographicCarrington(observer=hmi.observer_coordinate))
        .lon.to_value(u.deg)
    )
    assert hmi_spot["lon_deg"] == pytest.approx(expected_lon, abs=1e-10)


def test_fill_dark_holes_recovers_umbra_and_preserves_quiet_sun():
    from datetime import datetime
    from types import SimpleNamespace

    from astropy.wcs import WCS

    from ssc import pipeline
    from ssc.observation import HarpPatch, Observation

    # 1. Large dark umbra with an enclosed U-Net dropout hole in its core.
    continuum = np.full((30, 60), 48000.0)
    mask = np.zeros((30, 60), dtype=bool)
    mask[3:27, 3:27] = True
    continuum[3:27, 3:27] = 35000.0  # penumbra
    continuum[8:22, 8:22] = 18000.0  # outer umbra
    continuum[11:19, 11:19] = 6000.0  # darkest core
    mask[11:19, 11:19] = False  # simulated U-Net dropout hole

    # 2. Ring-shaped spot enclosing a bright quiet-Sun pocket.
    mask[3:27, 33:57] = True
    continuum[3:27, 33:57] = 35000.0
    mask[11:19, 41:49] = False
    continuum[11:19, 41:49] = 48000.0  # bright quiet-Sun pocket

    # 3. Invalid (NaN) and disallowed (outside HARP) pixels inside the dark hole.
    continuum[13, 13] = np.nan
    allowed = np.ones_like(mask)
    allowed[14, 14] = False

    repaired = detect.fill_dark_holes(mask, continuum, allowed=allowed)
    for scale in (0.01, 100.0):
        np.testing.assert_array_equal(
            detect.fill_dark_holes(mask, continuum * scale, allowed=allowed), repaired
        )
    # Dark core is recovered except NaN and disallowed pixels.
    expected_dark = np.ones((8, 8), dtype=bool)
    expected_dark[2, 2] = False  # NaN
    expected_dark[3, 3] = False  # disallowed
    np.testing.assert_array_equal(repaired[11:19, 11:19], expected_dark)
    # Bright quiet-Sun pocket stays empty.
    assert not repaired[11:19, 41:49].any()

    # After filling, K-means classifies the recovered dark core as umbra.
    clean_continuum = continuum.copy()
    clean_continuum[13, 13] = 6000.0
    filled_clean = detect.fill_dark_holes(mask, clean_continuum)
    _, spots = detect.components(filled_clean)
    _, cores, parents, unsplit = detect.separate_umbrae(clean_continuum, spots)
    assert cores[11:19, 11:19].all()
    assert parents == [1]
    assert unsplit == (2,)

    # 4. End-to-end _contour_one repairs the dark core and records provenance.
    w = WCS(naxis=2)
    w.wcs.ctype = ["HPLN-TAN", "HPLT-TAN"]
    w.wcs.crpix = [30.0, 15.0]
    w.wcs.cd = np.eye(2) / 3600.0
    full_map = SimpleNamespace(
        wcs=w,
        data=clean_continuum,
        submap=lambda bottom_left, top_right: SimpleNamespace(
            data=clean_continuum[
                int(bottom_left[1].value) : int(top_right[1].value) + 1,
                int(bottom_left[0].value) : int(top_right[0].value) + 1,
            ]
        ),
    )
    harp = HarpPatch(
        noaa=13354,
        harpnum=9729,
        time=datetime(2023, 7, 2, 5, 0, 0),
        bottom_left=(0, 0),
        top_right=(59, 29),
        bitmap=np.full((30, 60), 34, dtype=np.uint8),
        crota2=0.0,
        geometry=dict(
            IMCRPIX1=30.0,
            IMCRPIX2=15.0,
            IMCRVAL1=0.0,
            IMCRVAL2=0.0,
            CRVAL1=-29.0,
            CRVAL2=-14.0,
            CDELT1=1.0,
            CDELT2=1.0,
            CROTA2=0.0,
        ),
    )
    obs = Observation(harp.time, None, None, [harp])
    obs.prepared = lambda: (full_map, full_map)
    groups, info = pipeline._contour_one(
        obs, None, "cpu", True, predictor=lambda data, **kw: (mask, None, {})
    )
    assert info["whole_spot_hole_fill"] == "interior_dark_v1"
    assert info["alignment"]["harps"][0]["filled_dark_hole_pixels"] == 64
    assert groups[0].whole_spot_mask[11:19, 11:19].all()
    assert groups[0].umbra_mask[11:19, 11:19].all()
    assert not groups[0].whole_spot_mask[11:19, 41:49].any()
