"""Reproduce the 1 July 2023 comparisons offline from saved geometry.

Expected areas come from the earlier full-resolution run. No image intensities,
magnetic fields, model predictions, credentials or downloads are used here.
"""

import hashlib
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pytest
from astropy import units as u

from ssc.alignment import verify_pair
from ssc.measure import MSH_DEG2, heliographic_grid, spherical_grid, spot_area
from ssc.validation import compare_area

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
GEOMETRY = json.loads((DATA / "hmi-20230701.json").read_text(encoding="utf-8"))
REFERENCE = json.loads((HERE.parent / "benchmarks/hmi-20230701.json").read_text(encoding="utf-8"))


def geometry_map(kind):
    import sunpy.map

    # A broadcast array supplies the parent dimensions with one byte of data.
    # The WCS comes from the prepared, north-up image.
    pixels = np.broadcast_to(np.uint8(0), tuple(GEOMETRY["shape"]))
    return sunpy.map.Map(pixels, GEOMETRY[kind + "_wcs"].copy())


@pytest.fixture(scope="module")
def image():
    return geometry_map("continuum")


@pytest.fixture(scope="module")
def masks():
    path = DATA / "hmi-20230701.npz"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == GEOMETRY["masks_sha256"]
    with np.load(path, allow_pickle=False) as archive:
        return {key: archive[key] for key in archive.files}


def test_saved_geometry_and_inventory(image, masks):
    assert GEOMETRY["observed_utc"] == REFERENCE["observed_utc"]
    assert verify_pair(image, geometry_map("magnetogram")) < 1e-6
    assert len(GEOMETRY["files"]) == 19
    assert len(GEOMETRY["harps"]) == 17
    expected = {str(row["harpnum"]) for row in REFERENCE["numbered_harp_areas"]}
    assert set(masks) == expected and len(masks) == 10
    assert sum(np.count_nonzero(m & 2) for m in masks.values()) == 444716


def cartesian_area(image, x0, y0, size):
    """Third estimate from the length of a cross product of 3D tangents.

    No longitude derivative or spherical-triangle helper is used here.
    """
    y, x = np.mgrid[-1 : size + 1, -1 : size + 1]
    coords = image.pixel_to_world((x + x0) * u.pix, (y + y0) * u.pix).heliographic_stonyhurst
    xyz = np.moveaxis(coords.cartesian.xyz.to_value(u.m), 0, -1)
    unit = xyz / np.linalg.norm(xyz, axis=-1, keepdims=True)
    du = (unit[1:-1, 2:] - unit[1:-1, :-2]) / 2
    dv = (unit[2:, 1:-1] - unit[:-2, 1:-1]) / 2
    return float(np.linalg.norm(np.cross(du, dv), axis=-1).sum() * (180 / np.pi) ** 2)


@pytest.mark.parametrize(
    "expected",
    REFERENCE["areas"],
    ids=lambda row: f"B{row['latitude']:.2f}_L{row['longitude']:.2f}",
)
def test_published_area_comparison(image, expected, request):
    x, y = expected["bottom_left_px"]
    actual = compare_area(image, (x, y), (32, 32))
    request.node.user_properties.append(
        ("Measured Jacobian area (deg²)", float(actual["jacobian_deg2"]))
    )
    request.node.user_properties.append(
        ("Archived Jacobian area (deg²)", float(expected["jacobian_deg2"]))
    )
    request.node.user_properties.append(
        ("Relative area difference (absolute limit 0.0001)", float(actual["relative_difference"]))
    )
    request.node.user_properties.extend(
        [("Latitude (deg)", float(actual["latitude"])), ("CMD (deg)", float(actual["longitude"]))]
    )
    assert actual["valid_pixels"] == 1024
    for field in ("latitude", "longitude"):
        assert actual[field] == pytest.approx(expected[field], abs=1e-5)
    for field in ("gradient_deg2", "jacobian_deg2", "spherical_deg2"):
        assert actual[field] == pytest.approx(expected[field], rel=1e-6)
    assert abs(actual["relative_difference"]) < 1e-4
    cartesian = cartesian_area(image, x, y, 32)
    assert cartesian == pytest.approx(actual["spherical_deg2"], rel=1e-4)
    if (x, y) == (2032, 3032):
        # The originally reported difference is specific to this rectangle.
        assert actual["gradient_deg2"] / MSH_DEG2 == pytest.approx(66.9326, abs=0.0002)
        assert actual["jacobian_deg2"] / MSH_DEG2 == pytest.approx(54.68385, abs=0.0002)
        assert actual["legacy_relative_difference"] * 100 == pytest.approx(22.3992, abs=0.001)


@pytest.mark.parametrize(
    "expected", REFERENCE["numbered_harp_areas"], ids=lambda item: f"HARP-{item['harpnum']}"
)
def test_each_numbered_footprint(image, masks, expected, request):
    key = str(expected["harpnum"])
    bounds = GEOMETRY["harps"][key]
    valid = (masks[key] & 2) != 0
    assert int(valid.sum()) == expected["eligible_pixels"] == expected["valid_pixels"]
    # Crop empty margins without altering positions or centred derivatives.
    y, x = np.nonzero(valid)
    lo = np.asarray(bounds["lo"]) + [x.min(), y.min()]
    hi = np.asarray(bounds["lo"]) + [x.max(), y.max()]
    valid = valid[y.min() : y.max() + 1, x.min() : x.max() + 1]
    _, _, primary = heliographic_grid(image, lo, hi, valid.shape)
    reference = spherical_grid(image, lo, valid.shape)
    assert (
        np.isfinite(primary[valid]) & np.isfinite(reference[valid]) & (reference[valid] > 0)
    ).all()
    total = spot_area(primary, valid)["area_msh"]
    check = spot_area(reference, valid)["area_msh"]
    residual = total / check - 1
    pixel_error = float(np.max(np.abs(primary[valid] / reference[valid] - 1)))
    request.node.user_properties.extend(
        [
            ("Jacobian area (MSH)", float(total)),
            ("Spherical area (MSH)", float(check)),
            ("Relative residual (absolute limit 0.0002)", float(residual)),
            ("Max pixel error (limit 0.0003)", float(pixel_error)),
        ]
    )
    assert residual == pytest.approx(expected["relative_difference"], abs=1e-6)
    assert pixel_error == pytest.approx(expected["max_pixel_relative_error"], abs=2e-6)
    assert abs(residual) < 2e-4
    assert pixel_error < 3e-4


def test_shared_bitmap_pixels(masks, request):
    # Count pairwise intersections independently using absolute pixel IDs.
    width = GEOMETRY["shape"][1]
    pixels = {}
    for key, mask in masks.items():
        x0, y0 = GEOMETRY["harps"][key]["lo"]
        y, x = np.nonzero(mask & 1)
        pixels[key] = (y + y0) * width + x + x0
    shared = [
        np.intersect1d(a, b, assume_unique=True).size for a, b in combinations(pixels.values(), 2)
    ]
    request.node.user_properties.append(("Overlapping pairs", sum(1 for v in shared if v)))
    assert sorted(v for v in shared if v) == sorted(REFERENCE["shared_bitmap_pixels"])
