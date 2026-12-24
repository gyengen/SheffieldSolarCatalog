"""Independent surface integrals, grid invariants and export regression tests."""

import json
import sqlite3
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from astropy import units as u
from astropy.io import fits

import ssc
from ssc.io import write_sqlite
from ssc.measure import (
    AREA_METHOD,
    COMPARISON_AREA_METHOD,
    SOLAR_RADIUS_KM,
    heliographic_grid,
    spherical_grid,
    spot_area,
)
from ssc.validation import compare_area


class Grid:
    """Analytic WCS double. Transform integer centres and fractional corners."""

    def __init__(self, transform):
        self.transform = transform

    def pixel_to_world(self, x, y):
        lat, lon = self.transform(x.to_value(u.pix), y.to_value(u.pix))
        hgs = SimpleNamespace(lat=lat * u.deg, lon=lon * u.deg)
        return SimpleNamespace(heliographic_stonyhurst=hgs)


@pytest.mark.parametrize(
    "centre",
    [0.0, 35.21, 60.0, -60.0],
    ids=[
        "equator",
        "north_35.21deg",
        "north_60deg",
        "south_60deg",
    ],
)
def test_analytic_latitude_band(centre, request):
    # A one-degree square in coordinates. Integrate cos(latitude) exactly,
    # independently of the corner routine and SSC's unit conversion constants.
    n = 64
    image = Grid(lambda x, y: (centre + (y + 0.5) / n - 0.5, (x + 0.5) / n))
    _, _, pixels = heliographic_grid(image, (0, 0), (n - 1, n - 1), (n, n))
    measured = spot_area(pixels, np.ones_like(pixels, bool))
    omega = np.deg2rad(1) * (np.sin(np.deg2rad(centre + 0.5)) - np.sin(np.deg2rad(centre - 0.5)))
    request.node.user_properties.append(("Measured area (deg²)", float(measured["area_deg2"])))
    request.node.user_properties.append(
        ("Analytical area (deg², relative tolerance 1e-7)", float(omega * (180 / np.pi) ** 2))
    )
    assert measured["area_deg2"] == pytest.approx(omega * (180 / np.pi) ** 2, rel=1e-7)
    assert measured["area_msh"] == pytest.approx(omega * 1e6 / (2 * np.pi), rel=1e-7)
    assert measured["area_km2"] == pytest.approx(omega * SOLAR_RADIUS_KM**2, rel=1e-7)


@pytest.mark.parametrize(
    "angle",
    [0, 37, 90, 180],
    ids=[
        "rotation_0deg",
        "rotation_37deg",
        "rotation_90deg",
        "rotation_180deg",
    ],
)
@pytest.mark.parametrize(
    "sign",
    [-1, 1],
    ids=[
        "mirrored",
        "standard",
    ],
)
def test_rotated_and_mirrored_pixels_across_longitude_seam(angle, sign, request):
    c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))

    def project(x, y):
        lon = 180 + 0.03 * (c * x - s * y)
        return 35.21 + sign * 0.02 * (s * x + c * y), (lon + 180) % 360 - 180

    image = Grid(project)
    lat, _, a = heliographic_grid(image, (-4, -2), (4, 2), (5, 9))
    expected = 0.03 * 0.02 * np.cos(np.deg2rad(lat))
    request.node.user_properties.extend(
        [
            ("Maximum relative error vs analytic", float(np.max(np.abs(a / expected - 1)))),
            (
                "Maximum relative error vs spherical",
                float(np.max(np.abs(a / spherical_grid(image, (-4, -2), a.shape) - 1))),
            ),
        ]
    )
    np.testing.assert_allclose(a, expected, rtol=1e-10)
    np.testing.assert_allclose(a, spherical_grid(image, (-4, -2), a.shape), rtol=1e-6)


def test_shear_and_submap_boundaries():
    image = Grid(lambda x, y: (-30 + 0.01 * x + 0.04 * y, 1 + 0.03 * x + 0.02 * y + 0.00001 * x**3))
    lat, _, large = heliographic_grid(image, (0, 0), (9, 159), (160, 10))
    # The cubic longitude derivative has a known step-one central difference.
    x = np.arange(10)
    expected = np.cos(np.deg2rad(lat)) * (0.04 * (0.03 + 0.00001 * (3 * x * x + 1)) - 0.02 * 0.01)
    np.testing.assert_allclose(large, expected, rtol=1e-10)
    for x, y, nx, ny in [(0, 0, 1, 1), (2, 127, 1, 5), (4, 128, 5, 1), (1, 125, 9, 35)]:
        _, _, small = heliographic_grid(image, (x, y), (x + nx - 1, y + ny - 1), (ny, nx))
        np.testing.assert_allclose(small, large[y : y + ny, x : x + nx], rtol=1e-12)


def test_bad_geometry_stays_local_and_is_not_zero_area():
    def project(x, y):
        return y * 0.03, np.where((x == 2) & (y == 2), np.nan, x * 0.03)

    _, _, a = heliographic_grid(Grid(project), (0, 0), (4, 4), (5, 5))
    assert np.isnan(a[2, 2]) and np.isnan(a[2, 1]) and np.isnan(a[1, 2])
    assert np.isfinite(a[:, 4]).all()
    assert np.isnan(spot_area(a, np.ones_like(a, bool))["area_msh"])
    assert spot_area(a, np.isfinite(a))["area_msh"] > 0


def test_area_method_in_archived_products(tmp_path):
    c = ssc.example(tmp_path, formats=("sqlite", "csv", "fits"))
    data = c.measure()
    assert set(data.area_method) == {AREA_METHOD}
    np.testing.assert_allclose(data.area_msh, data.spherical_area_msh, rtol=1e-5)
    flat = pd.read_csv(tmp_path / "catalog.csv")
    assert set(flat.area_method) == {AREA_METHOD}
    np.testing.assert_allclose(flat.area_km2, data.area_km2)
    with sqlite3.connect(tmp_path / "catalog.sqlite") as db:
        assert db.execute("SELECT DISTINCT area_method FROM features").fetchall() == [
            (AREA_METHOD,)
        ]
        assert db.execute(
            "SELECT schema_version,area_method,comparison_area_method FROM metadata"
        ).fetchone() == ("2.5", AREA_METHOD, COMPARISON_AREA_METHOD)
    meta = json.loads((tmp_path / "catalog_metadata.json").read_text())
    assert meta["method"]["area"] == meta["model"]["area_method"] == AREA_METHOD
    assert meta["method"]["comparison_area"] == COMPARISON_AREA_METHOD
    for path in c.files:
        if path.suffix == ".fits":
            header = fits.getheader(path)
            assert (header["AREAMETH"], header["AREACOMP"]) == (AREA_METHOD, COMPARISON_AREA_METHOD)
            assert header["AREARAD"] == SOLAR_RADIUS_KM


def test_old_area_table_is_not_silently_mixed(tmp_path):
    path = tmp_path / "legacy.sqlite"
    write_sqlite(pd.DataFrame([dict(spot_key="first", area_msh=100.0)]), path)
    with pytest.raises(ValueError, match="Legacy area"):
        write_sqlite(
            pd.DataFrame([dict(spot_key="second", area_msh=80.0, area_method=AREA_METHOD)]), path
        )
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT * FROM spots").fetchall() == [("first", 100.0)]


def test_old_bias_confined_to_diagnostic(request):
    image = Grid(lambda x, y: (60 + 0.001 * y, 0.001 * x))
    diagnostic = compare_area(image, (-5, -5), (11, 11))
    request.node.user_properties.extend(
        [
            ("Legacy relative difference", float(diagnostic["legacy_relative_difference"])),
            ("Current relative difference", float(diagnostic["relative_difference"])),
        ]
    )
    assert diagnostic["legacy_relative_difference"] == pytest.approx(1, abs=1e-6)
    assert abs(diagnostic["relative_difference"]) < 1e-6


def test_remeasure_legacy_labels_without_overwriting_archive(tmp_path):
    """Recreate a dev4-style table around retained masks, then read and remeasure."""
    index = ssc.example(tmp_path, formats=("sqlite",))
    group = index[0]
    lat, lon, _ = group.grid("continuum")
    old_area = np.abs(np.gradient(lat, axis=0) * np.gradient(lon, axis=1))
    mask = group.whole_spot_mask
    expected = spot_area(old_area, mask)
    with sqlite3.connect(index._path) as db:
        # This is a temporary test database. Reconstruct the earlier table
        # layout without requiring ALTER TABLE DROP on older SQLite builds.
        cols = [c[1] for c in db.execute("PRAGMA table_info(spots)") if c[1] != "area_method"]
        query = ",".join(f'"{c}"' for c in cols)
        db.execute(f"CREATE TABLE legacy AS SELECT {query} FROM spots")
        db.execute("DROP TABLE spots")
        db.execute("ALTER TABLE legacy RENAME TO spots")
        db.execute(
            "UPDATE spots SET area_msh=?,area_deg2=?,area_km2=? "
            "WHERE feature='whole_spot' AND obs_type='continuum'",
            (expected["area_msh"], expected["area_deg2"], expected["area_km2"]),
        )
    before = index._path.read_bytes()
    old = ssc.open_catalog(tmp_path)

    def outer(table):
        return table.query("feature=='whole_spot' and obs_type=='continuum'").iloc[0]

    saved = outer(old.measure())
    recomputed = outer(old[0].measure())
    assert saved.area_method == "gradient_product_v1"
    assert saved.area_msh == pytest.approx(29.90281856, rel=1e-6)
    assert recomputed.area_method == AREA_METHOD
    assert recomputed.area_msh == pytest.approx(29.86120844, rel=1e-6)
    assert recomputed.area_msh == pytest.approx(recomputed.spherical_area_msh, rel=1e-5)
    assert index._path.read_bytes() == before
