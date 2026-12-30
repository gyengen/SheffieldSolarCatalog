"""Regression checks for scientific measurements, views and publication."""

import sqlite3

import numpy as np
import pandas as pd
import pytest
from scipy import stats

import ssc
from ssc.example import _run_example
from ssc.measure import measure_group, spot_statistics
from ssc.metrics import enrich, magnetic, morphology


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    return ssc.example(
        tmp_path_factory.mktemp("sample"),
        formats=("html", "csv", "sqlite"),
        columns=["area_msh", "signed_flux_mx"],
    )


def test_flux_and_weighted_centre(request):
    field = np.array([[2.0, -3.0]])
    area = np.array([[1.0, 4.0]])
    use = np.ones_like(area, bool)
    m = magnetic(field, area, use, (10, 5), "G")
    request.node.user_properties.append(
        ("Signed flux (Mx, expected −100000000000)", float(m["signed_flux_mx"]))
    )
    request.node.user_properties.append(
        ("Unsigned flux (Mx, expected 140000000000)", float(m["unsigned_flux_mx"]))
    )
    assert m["positive_flux_mx"] == 2e10 and m["negative_flux_mx"] == -12e10
    assert m["unsigned_flux_mx"] == 14e10 and m["signed_flux_mx"] == -10e10
    assert m["magnetic_x_px"] == pytest.approx(10 + 12 / 14)
    assert m["magnetic_y_px"] == 5
    assert np.isnan(magnetic(field, area, use, (0, 0), "unknown")["unsigned_flux_mx"])
    field[0, 1] = np.nan
    m = magnetic(field, area, use, (0, 0), "G")
    assert m["flux_valid_fraction"] == pytest.approx(0.2)
    assert np.isnan(m["signed_flux_mx"])


def test_custom_snapshot_and_reexport(demo, tmp_path):
    assert demo.verify()["ok"]
    df = pd.read_csv(demo.out_dir / "catalog.csv")
    assert list(df) == ssc.output_columns(["area_msh", "signed_flux_mx"])
    with sqlite3.connect(demo.out_dir / "catalog.sqlite") as db:
        assert set(pd.read_sql_query("SELECT * FROM spots", db)) == set(df) | {"spot_key"}
        assert db.execute("SELECT spots,umbrae FROM regions").fetchone() == (1, 1)
    demo.export(tmp_path, formats="csv", columns="all", include_regions=False)
    assert list(pd.read_csv(tmp_path / "catalog.csv")) == ssc.output_columns("all")
    assert not (tmp_path / "regions.csv").exists()
    assert "quality_flags" in demo.measure()


def test_area_and_contrast(demo, request):
    whole = demo.spots("all").iloc[0]
    request.node.user_properties.extend(
        [
            ("Umbral fraction", float(whole.umbra_fraction)),
            ("Whole area (MSH)", float(whole.area_msh)),
            ("Contrast", float(whole.intensity_contrast)),
        ]
    )
    assert whole.umbra_count == 1 and whole.has_umbra
    assert whole.umbra_fraction == pytest.approx(demo.umbrae().area_msh.iloc[0] / whole.area_msh)
    assert np.pi * (whole.diameter_km / 2) ** 2 == pytest.approx(whole.area_km2)
    assert whole.intensity_contrast == pytest.approx(whole["mean"] / whole.background_intensity - 1)
    assert 0.99 < whole.mu <= 1 and whole.limb_distance_arcsec > 0
    assert whole.unsigned_flux_mx > 0 and pd.isna(whole.nn_mean_probability)
    assert len(demo.quality_report()) == 3
    assert demo.regions().area_msh.iloc[0] == pytest.approx(whole.area_msh)
    assert demo.regions().unsigned_flux_mx.iloc[0] == pytest.approx(whole.unsigned_flux_mx)


def test_probability_and_shape(demo, request):
    g = demo[0]
    g.probabilities = np.full(g.shape, 0.7)
    g.probabilities[1, 2] = 1
    box = np.s_[0:3, 0:5]
    m = morphology(g, box, np.ones((3, 5), bool), (2, 1), "whole_spot", 1)
    request.node.user_properties.extend(
        [
            ("Mean probability", float(m["nn_mean_probability"])),
            ("Boundary probability", float(m["nn_boundary_probability"])),
            ("Eccentricity", float(m["eccentricity"])),
        ]
    )
    assert m["touches_boundary"] and m["orientation_deg"] == pytest.approx(0)
    assert m["nn_boundary_probability"] == pytest.approx(0.7)
    assert m["nn_mean_probability"] == pytest.approx(0.72)
    assert 0 < m["eccentricity"] < 1


def test_html_and_plot(demo):
    import matplotlib.pyplot as plt

    html = (demo.out_dir / "report.html").read_text()
    assert html.count("data:image/png;base64,") >= 3 and "Synthetic demonstration" in html
    assert str(demo.out_dir) not in html
    fig = demo.select(noaa=19999).plot_evolution("unsigned_flux_mx")
    assert len(fig.axes[0].lines) == 1
    plt.close(fig)


def test_quiet_overlap_and_filter(tmp_path):
    c = _run_example(tmp_path, ["csv"], True, None, ["quiet", "overlap"])
    r = c.regions()
    assert len(r) == 3 and r.iloc[0].spots == 0 and r.iloc[0].area_msh == 0
    assert all("overlapping_harp" in x for x in r.quality_flags[1:])
    assert c.select(noaa=42).spots().empty
    assert c.select(noaa=42).regions().empty


@pytest.mark.parametrize("preset", ["basic", "magnetic", "morphology", "quality", "all"])
def test_preset(preset, demo, request):
    request.node.user_properties.append(("Selected columns", len(ssc.output_columns(preset))))
    assert set(ssc.output_columns(preset)) <= set(demo.measure())
    with pytest.raises(ValueError, match="Unknown column"):
        ssc.plan("2023-01-01", columns=["bogus"])


def test_parquet(tmp_path):
    pytest.importorskip("pyarrow")
    c = ssc.example(tmp_path, formats="parquet", columns="magnetic")
    assert c.verify()["ok"]
    assert list(pd.read_parquet(tmp_path / "catalog.parquet")) == ssc.output_columns("magnetic")
    assert pd.read_parquet(tmp_path / "regions.parquet").spots.tolist() == [1]
    c.export(tmp_path / "selected", formats="parquet", columns=["area_msh"])
    assert "sum" not in pd.read_parquet(tmp_path / "selected/catalog.parquet")


def test_magnetic_column_selection(demo):
    raw = demo.measure()
    mag_spot = raw[(raw.feature == "whole_spot") & (raw.obs_type == "magnetogram")].iloc[0]
    cont_spot = raw[(raw.feature == "whole_spot") & (raw.obs_type == "continuum")].iloc[0]
    mag_umbra = raw[(raw.feature == "umbra") & (raw.obs_type == "magnetogram")].iloc[0]

    preset_df = demo.spots("magnetic")
    expanded_df = demo.spots(ssc.output_columns("magnetic"))
    pd.testing.assert_frame_equal(preset_df, expanded_df)
    assert preset_df.iloc[0]["unit"] == mag_spot["unit"] == "G"
    assert preset_df.iloc[0]["mean"] == pytest.approx(mag_spot["mean"])

    custom_spot = demo.spots(["quantity", "mean", "min", "max", "unit", "unsigned_flux_mx"]).iloc[0]
    assert custom_spot["quantity"] == "radial_field_estimate"
    assert custom_spot["unit"] == "G"
    assert custom_spot["mean"] == pytest.approx(mag_spot["mean"])
    assert custom_spot["max"] == pytest.approx(mag_spot["max"])

    custom_umbra = demo.umbrae(["quantity", "mean", "unit", "unsigned_flux_mx"]).iloc[0]
    assert custom_umbra["quantity"] == "radial_field_estimate"
    assert custom_umbra["unit"] == "G"
    assert custom_umbra["mean"] == pytest.approx(mag_umbra["mean"])

    continuum_only = demo.spots(["quantity", "mean", "unit", "area_msh"]).iloc[0]
    assert continuum_only["quantity"] == "corrected_continuum"
    assert continuum_only["mean"] == pytest.approx(cont_spot["mean"])

    mixed = demo.spots(["quantity", "mean", "unsigned_flux_mx", "intensity_contrast"]).iloc[0]
    assert mixed["quantity"] == "corrected_continuum"
    assert mixed["mean"] == pytest.approx(cont_spot["mean"])

    all_preset = demo.spots("all").iloc[0]
    all_expanded = demo.spots(ssc.output_columns("all")).iloc[0]
    assert all_preset["quantity"] == all_expanded["quantity"] == "corrected_continuum"
    assert all_preset["mean"] == pytest.approx(cont_spot["mean"])
    assert all_expanded["mean"] == pytest.approx(cont_spot["mean"])


def test_statistical_moments(demo, request):
    g = demo[0]

    def run_enrich(values, mask, obs_type):
        box = (slice(0, mask.shape[0]), slice(0, mask.shape[1]))
        valid = int(np.count_nonzero(np.isfinite(values) & mask))
        row = {
            "feature": "whole_spot",
            "spot_id": 1,
            "obs_type": obs_type,
            "unit": "G" if obs_type == "magnetogram" else "DN",
            "n_pixels": int(mask.sum()),
            "n_valid": valid,
            "valid_fraction": valid / int(mask.sum()),
            "area_km2": float(mask.sum()),
            "spherical_area_km2": float(mask.sum()),
            "r_arcsec": 10.0,
            "mu": 1.0,
            "touches_boundary": 0,
            "x_px": 0.0,
            "y_px": 0.0,
            **spot_statistics(values, mask),
        }
        areas = np.ones_like(values, dtype=float)
        enrich(row, g, values, areas, box, mask, 50000.0, 960.0, 1.0, 1)
        return row

    # 1. Analytical asymmetric continuum intensity: [1, 1, 1, 5]
    #    mean=2, var=3, m3=6 -> skew = 2/sqrt(3); m4=21 -> excess kurtosis = 21/9 - 3 = -2/3.
    asym_int = np.array([[1.0, 1.0], [1.0, 5.0]])
    mask_2x2 = np.ones((2, 2), dtype=bool)
    row_int = run_enrich(asym_int, mask_2x2, "continuum")
    want_skew = 2.0 / np.sqrt(3.0)
    want_kurt = -2.0 / 3.0
    assert row_int["intensity_skewness"] == pytest.approx(want_skew, abs=1e-12)
    assert row_int["intensity_excess_kurtosis"] == pytest.approx(want_kurt, abs=1e-12)
    assert row_int["intensity_skewness"] == pytest.approx(
        float(stats.skew(asym_int.ravel(), bias=True)), abs=1e-12
    )
    assert row_int["intensity_excess_kurtosis"] == pytest.approx(
        float(stats.kurtosis(asym_int.ravel(), fisher=True, bias=True)), abs=1e-12
    )
    assert "field_skewness" not in row_int and "field_excess_kurtosis" not in row_int

    # Affine invariance (a * I + b, a > 0) for continuum moments.
    scaled_int = run_enrich(250.0 * asym_int + 12000.0, mask_2x2, "continuum")
    assert scaled_int["intensity_skewness"] == pytest.approx(want_skew, abs=1e-12)
    assert scaled_int["intensity_excess_kurtosis"] == pytest.approx(want_kurt, abs=1e-12)

    # 2. Analytical symmetric two-point signed magnetic field: skew = 0, excess kurtosis = -2.
    sym_field = np.array([[-400.0, -400.0], [400.0, 400.0]])
    row_sym = run_enrich(sym_field, mask_2x2, "magnetogram")
    assert row_sym["field_skewness"] == pytest.approx(0.0, abs=1e-12)
    assert row_sym["field_excess_kurtosis"] == pytest.approx(-2.0, abs=1e-12)
    assert "intensity_skewness" not in row_sym and "intensity_excess_kurtosis" not in row_sym

    # 3. Leptokurtic asymmetric signed magnetic field + sign-flip antisymmetry/symmetry.
    lepto_vals = np.array([[-100.0, -100.0, -100.0, -100.0, 0.0], [0.0, 0.0, 0.0, 100.0, 1200.0]])
    mask_2x5 = np.ones((2, 5), dtype=bool)
    row_pos = run_enrich(lepto_vals, mask_2x5, "magnetogram")
    row_neg = run_enrich(-lepto_vals, mask_2x5, "magnetogram")
    ref_skew = float(stats.skew(lepto_vals.ravel(), bias=True))
    ref_kurt = float(stats.kurtosis(lepto_vals.ravel(), fisher=True, bias=True))
    assert ref_kurt > 3.0
    assert row_pos["field_skewness"] == pytest.approx(ref_skew, abs=1e-12)
    assert row_pos["field_excess_kurtosis"] == pytest.approx(ref_kurt, abs=1e-12)
    assert row_neg["field_skewness"] == pytest.approx(-ref_skew, abs=1e-12)
    assert row_neg["field_excess_kurtosis"] == pytest.approx(ref_kurt, abs=1e-12)

    # 4. NaN handling: NaN pixels are excluded (never treated as zero).
    nan_int = np.array([[1.0, 1.0, np.nan], [1.0, 5.0, 999.0]])
    nan_mask = np.array([[True, True, True], [True, True, False]])
    row_nan = run_enrich(nan_int, nan_mask, "continuum")
    assert row_nan["n_valid"] == 4 and "missing_samples" in row_nan["quality_flags"]
    assert row_nan["intensity_skewness"] == pytest.approx(want_skew, abs=1e-12)
    assert row_nan["intensity_excess_kurtosis"] == pytest.approx(want_kurt, abs=1e-12)

    # 5. Constant distributions (std == 0) and insufficient samples (n_valid < 4) stay undefined.
    const_row_i = run_enrich(np.full((2, 3), 500.0), np.ones((2, 3), dtype=bool), "continuum")
    const_row_b = run_enrich(np.full((2, 3), -800.0), np.ones((2, 3), dtype=bool), "magnetogram")
    assert (
        "intensity_skewness" not in const_row_i and "intensity_excess_kurtosis" not in const_row_i
    )
    assert "field_skewness" not in const_row_b and "field_excess_kurtosis" not in const_row_b

    small_vals = np.array([[1.0, 2.0], [9.0, 0.0]])
    small_mask = np.array([[True, True], [True, False]])
    small_row = run_enrich(small_vals, small_mask, "continuum")
    assert "intensity_skewness" not in small_row and "intensity_excess_kurtosis" not in small_row

    nan_3valid = np.array([[1.0, 2.0], [9.0, np.nan]])
    row_3valid = run_enrich(nan_3valid, mask_2x2, "magnetogram")
    assert row_3valid["n_valid"] == 3
    assert "field_skewness" not in row_3valid and "field_excess_kurtosis" not in row_3valid

    # 6. End-to-end catalogue check via measure_group() against independent SciPy moments.
    table = pd.DataFrame(measure_group(g))
    cont_spot = table[(table.obs_type == "continuum") & (table.feature == "whole_spot")].iloc[0]
    mag_spot = table[(table.obs_type == "magnetogram") & (table.feature == "whole_spot")].iloc[0]
    cont_vals = np.asarray(g.cutout("continuum").data, dtype=float)[g.whole_spot_mask]
    mag_vals = np.asarray(g.cutout("magnetogram").data, dtype=float)[g.whole_spot_mask]
    cont_vals = cont_vals[np.isfinite(cont_vals)]
    mag_vals = mag_vals[np.isfinite(mag_vals)]
    e2e_errors = [
        abs(cont_spot["intensity_skewness"] - float(stats.skew(cont_vals, bias=True))),
        abs(
            cont_spot["intensity_excess_kurtosis"]
            - float(stats.kurtosis(cont_vals, fisher=True, bias=True))
        ),
        abs(mag_spot["field_skewness"] - float(stats.skew(mag_vals, bias=True))),
        abs(
            mag_spot["field_excess_kurtosis"]
            - float(stats.kurtosis(mag_vals, fisher=True, bias=True))
        ),
    ]
    assert max(e2e_errors) < 1e-12
    assert pd.isna(cont_spot["field_skewness"]) and pd.isna(mag_spot["intensity_skewness"])

    max_err = max(
        abs(row_int["intensity_skewness"] - want_skew),
        abs(row_int["intensity_excess_kurtosis"] - want_kurt),
        abs(row_pos["field_skewness"] - ref_skew),
        abs(row_pos["field_excess_kurtosis"] - ref_kurt),
        *e2e_errors,
    )
    request.node.user_properties.extend(
        [
            ("Maximum moment absolute error", float(max_err)),
            ("Asymmetric continuum skewness", float(row_int["intensity_skewness"])),
            ("Leptokurtic field excess kurtosis", float(row_pos["field_excess_kurtosis"])),
        ]
    )


def test_magnetic_centroids_and_offset(demo, request):
    g = demo[0]

    def enrich_mag(field, area_km2, mask, origin):
        box = (slice(0, mask.shape[0]), slice(0, mask.shape[1]))
        yy, xx = np.nonzero(mask)
        gx = origin[0] + float(xx.mean())
        gy = origin[1] + float(yy.mean())
        valid = int(np.count_nonzero(np.isfinite(field) & mask))
        row = {
            "feature": "whole_spot",
            "spot_id": 1,
            "obs_type": "magnetogram",
            "unit": "G",
            "n_pixels": int(mask.sum()),
            "n_valid": valid,
            "valid_fraction": valid / int(mask.sum()),
            "area_km2": float(area_km2[mask].sum()),
            "spherical_area_km2": float(area_km2[mask].sum()),
            "r_arcsec": 10.0,
            "mu": 1.0,
            "touches_boundary": 0,
            "x_px": gx,
            "y_px": gy,
            **spot_statistics(field, mask),
        }
        # Clone minimal roi offset for enrich() origin calculation.
        proxy = type(
            "_Group",
            (),
            {
                "overlap": False,
                "unsplit_ids": (),
                "umbra_mask": np.zeros_like(mask, dtype=bool),
                "whole_spot_mask": mask,
                "roi": (origin, (origin[0] + mask.shape[1] - 1, origin[1] + mask.shape[0] - 1)),
            },
        )()
        enrich(row, proxy, field, area_km2, box, mask, np.nan, 960.0, 1.0, 1)
        return row

    # 1. Symmetric mixed-polarity magnitude distribution -> zero centroid offset.
    sym_mask = np.ones((3, 3), dtype=bool)
    sym_field = np.array([[200.0, 300.0, -200.0], [300.0, -500.0, 300.0], [-200.0, 300.0, 200.0]])
    sym_area = np.ones((3, 3), dtype=float) * 2.5
    sym_origin = (120, 45)
    sym_row = enrich_mag(sym_field, sym_area, sym_mask, sym_origin)
    assert sym_row["magnetic_x_px"] == pytest.approx(121.0, abs=1e-12)
    assert sym_row["magnetic_y_px"] == pytest.approx(46.0, abs=1e-12)
    assert sym_row["centroid_offset_px"] == pytest.approx(0.0, abs=1e-12)

    # 2. 2D asymmetric mixed-polarity field with non-uniform pixel area and full-disc offset.
    asym_mask = np.array(
        [
            [True, True, True, False],
            [True, True, True, True],
            [False, True, True, True],
        ]
    )
    asym_field = np.array(
        [
            [100.0, -300.0, 50.0, 999.0],
            [200.0, -100.0, 800.0, -400.0],
            [-999.0, 50.0, -250.0, 1200.0],
        ]
    )
    asym_area = np.array(
        [
            [1.0, 1.2, 1.4, 1.6],
            [1.1, 1.3, 1.5, 1.7],
            [1.2, 1.4, 1.6, 1.8],
        ]
    )
    origin = (310, 205)
    asym_row = enrich_mag(asym_field, asym_area, asym_mask, origin)
    yy, xx = np.nonzero(asym_mask)
    weights = np.abs(asym_field[asym_mask]) * asym_area[asym_mask] * 1e10
    want_mx = origin[0] + float(np.sum(xx * weights) / np.sum(weights))
    want_my = origin[1] + float(np.sum(yy * weights) / np.sum(weights))
    want_gx = origin[0] + float(xx.mean())
    want_gy = origin[1] + float(yy.mean())
    want_offset = float(np.hypot(want_mx - want_gx, want_my - want_gy))
    assert asym_row["magnetic_x_px"] == pytest.approx(want_mx, abs=1e-12)
    assert asym_row["magnetic_y_px"] == pytest.approx(want_my, abs=1e-12)
    assert asym_row["centroid_offset_px"] == pytest.approx(want_offset, abs=1e-12)

    # 3. Purely negative asymmetric polarity (verifies unsigned-flux > 0 guard for neg < 0).
    neg_field = -np.abs(asym_field)
    neg_row = enrich_mag(neg_field, asym_area, asym_mask, origin)
    assert neg_row["positive_flux_mx"] == 0.0 and neg_row["negative_flux_mx"] < 0.0
    assert neg_row["magnetic_x_px"] == pytest.approx(want_mx, abs=1e-12)
    assert neg_row["magnetic_y_px"] == pytest.approx(want_my, abs=1e-12)
    assert neg_row["centroid_offset_px"] == pytest.approx(want_offset, abs=1e-12)

    # 4. Zero unsigned flux -> magnetic centroids and offset must remain NaN.
    zero_row = enrich_mag(np.zeros((3, 3)), np.ones((3, 3)), sym_mask, (10, 20))
    assert zero_row["unsigned_flux_mx"] == 0.0
    assert np.isnan(zero_row["magnetic_x_px"]) and np.isnan(zero_row["magnetic_y_px"])
    assert "centroid_offset_px" not in zero_row

    # 5. Partial NaN field sample suppresses centroids and offset.
    partial_field = asym_field.copy()
    partial_field[1, 1] = np.nan
    partial_row = enrich_mag(partial_field, asym_area, asym_mask, origin)
    assert np.isnan(partial_row["magnetic_x_px"]) and np.isnan(partial_row["magnetic_y_px"])
    assert (
        "centroid_offset_px" not in partial_row
        and "flux_unavailable" in partial_row["quality_flags"]
    )

    # 6. End-to-end check on demo SunspotGroup via measure_group().
    table = pd.DataFrame(measure_group(g))
    mag_spot = table[(table.obs_type == "magnetogram") & (table.feature == "whole_spot")].iloc[0]
    mag_data = np.asarray(g.cutout("magnetogram").data, dtype=float)
    _, _, deg2_areas = g.grid("magnetogram")
    mask_e2e = g.whole_spot_mask
    ey, ex = np.nonzero(mask_e2e)
    w_e2e = np.abs(mag_data[mask_e2e]) * deg2_areas[mask_e2e]
    x0, y0 = g.roi[0]
    e2e_mx = x0 + float(np.sum(ex * w_e2e) / np.sum(w_e2e))
    e2e_my = y0 + float(np.sum(ey * w_e2e) / np.sum(w_e2e))
    e2e_off = float(np.hypot(e2e_mx - (x0 + float(ex.mean())), e2e_my - (y0 + float(ey.mean()))))
    assert mag_spot["magnetic_x_px"] == pytest.approx(e2e_mx, abs=1e-11)
    assert mag_spot["magnetic_y_px"] == pytest.approx(e2e_my, abs=1e-11)
    assert mag_spot["centroid_offset_px"] == pytest.approx(e2e_off, abs=1e-11)

    max_err = max(
        abs(asym_row["magnetic_x_px"] - want_mx),
        abs(asym_row["magnetic_y_px"] - want_my),
        abs(asym_row["centroid_offset_px"] - want_offset),
        abs(mag_spot["centroid_offset_px"] - e2e_off),
    )
    request.node.user_properties.extend(
        [
            ("Maximum centroid/offset error (px)", float(max_err)),
            ("Asymmetric centroid offset (px)", float(asym_row["centroid_offset_px"])),
            ("Symmetric centroid offset (px)", float(sym_row["centroid_offset_px"])),
        ]
    )


def test_regions_enriched(demo, tmp_path):
    from ssc.analysis import REGION_ENRICHED, aggregate_enriched

    # Streaming CSV/SQLite exports and CatalogIndex.regions_enriched()
    re_df = demo.regions_enriched()
    assert list(re_df) == REGION_ENRICHED
    assert len(re_df) == 1 and re_df.spots.iloc[0] == 1 and re_df.umbrae.iloc[0] == 1
    assert re_df.largest_spot_fraction.iloc[0] == pytest.approx(1.0)
    assert re_df.r_arcsec.iloc[0] == pytest.approx(
        np.hypot(re_df.x_arcsec.iloc[0], re_df.y_arcsec.iloc[0])
    )
    assert list(pd.read_csv(demo.out_dir / "regions_enriched.csv")) == REGION_ENRICHED
    with sqlite3.connect(demo.out_dir / "catalog.sqlite") as db:
        assert list(pd.read_sql_query("SELECT * FROM regions_enriched", db)) == REGION_ENRICHED
    demo.export(tmp_path / "noreg", formats="csv", columns="basic", include_regions=False)
    assert not (tmp_path / "noreg" / "regions_enriched.csv").exists()
    assert "Experimental" in ssc.describe("mean_field_g")
    assert "count" in ssc.describe("unsplit_spots")

    # Controlled multi-spot group: Carrington 359°/1° wrap, unsplit count, magnetogram join
    rows = [
        {
            "feature": "whole_spot",
            "obs_type": "continuum",
            "feature_id": "s1",
            "area_msh": 100.0,
            "area_km2": 300.0,
            "x_arcsec": 10.0,
            "y_arcsec": 20.0,
            "lat_deg": 10.0,
            "lcm_deg": 5.0,
            "lon_deg": 359.0,
            "mu": 0.9,
            "intensity_contrast": -0.4,
            "quality_flags": "ok",
        },
        {
            "feature": "whole_spot",
            "obs_type": "continuum",
            "feature_id": "s2",
            "area_msh": 100.0,
            "area_km2": 300.0,
            "x_arcsec": 30.0,
            "y_arcsec": 60.0,
            "lat_deg": 20.0,
            "lcm_deg": 15.0,
            "lon_deg": 1.0,
            "mu": 0.7,
            "intensity_contrast": -0.2,
            "quality_flags": "unsplit",
        },
        {
            "feature": "umbra",
            "obs_type": "continuum",
            "feature_id": "u1",
            "quality_flags": "ok",
        },
        {
            "feature": "whole_spot",
            "obs_type": "magnetogram",
            "feature_id": "s1",
            "mean": 100.0,
            "positive_flux_mx": 5e20,
            "negative_flux_mx": -1e20,
            "signed_flux_mx": 4e20,
            "unsigned_flux_mx": 6e20,
            "quality_flags": "ok",
        },
        {
            "feature": "whole_spot",
            "obs_type": "magnetogram",
            "feature_id": "s2",
            "mean": -300.0,
            "positive_flux_mx": 1e20,
            "negative_flux_mx": -3e20,
            "signed_flux_mx": -2e20,
            "unsigned_flux_mx": 4e20,
            "quality_flags": "ok",
        },
    ]
    rec = dict(
        zip(
            REGION_ENRICHED,
            aggregate_enriched(("2023-07-01T00:00:00", 13354, 9912), rows),
            strict=True,
        )
    )
    assert rec["spots"] == 2 and rec["umbrae"] == 1 and rec["unsplit_spots"] == 1
    assert rec["area_msh"] == pytest.approx(200.0) and rec["area_km2"] == pytest.approx(600.0)
    assert rec["largest_spot_fraction"] == pytest.approx(0.5)
    assert rec["lon_deg"] == pytest.approx(0.0, abs=1e-12)
    assert rec["x_arcsec"] == pytest.approx(20.0) and rec["y_arcsec"] == pytest.approx(40.0)
    assert rec["r_arcsec"] == pytest.approx(np.hypot(20.0, 40.0))
    assert (rec["x_arcsec_min"], rec["x_arcsec_max"]) == (10.0, 30.0)
    assert (rec["y_arcsec_min"], rec["y_arcsec_max"]) == (20.0, 60.0)
    assert rec["mu_aw"] == pytest.approx(0.8) and rec["contrast_aw"] == pytest.approx(-0.3)
    assert rec["mean_field_g"] == pytest.approx(-100.0)
    assert rec["signed_flux_mx"] == pytest.approx(2e20)
    assert rec["unsigned_flux_mx"] == pytest.approx(10e20)
    assert rec["flux_imbalance"] == pytest.approx(0.2)

    # Missing magnetogram flux propagates None (never 0)
    missing_mag = [dict(r) for r in rows]
    missing_mag[4]["unsigned_flux_mx"] = np.nan
    mrec = dict(
        zip(
            REGION_ENRICHED,
            aggregate_enriched(("2023-07-01T00:00:00", 13354, 9912), missing_mag),
            strict=True,
        )
    )
    assert mrec["unsigned_flux_mx"] is None and mrec["flux_imbalance"] is None

    # Invalid magnetogram units and incomplete spot fields propagate None
    for bad_unit in ("unknown", "DN/s"):
        bad_mag = [dict(r) for r in rows]
        bad_mag[3]["unit"] = bad_unit
        brec = dict(
            zip(
                REGION_ENRICHED,
                aggregate_enriched(("2023-07-01T00:00:00", 13354, 9912), bad_mag),
                strict=True,
            )
        )
        assert brec["mean_field_g"] is None

    for col, out_cols in (
        ("lat_deg", ("lat_deg",)),
        ("x_arcsec", ("x_arcsec", "r_arcsec", "x_arcsec_min", "x_arcsec_max")),
        ("intensity_contrast", ("contrast_aw",)),
    ):
        partial = [dict(r) for r in rows]
        partial[1][col] = np.nan
        prec = dict(
            zip(
                REGION_ENRICHED,
                aggregate_enriched(("2023-07-01T00:00:00", 13354, 9912), partial),
                strict=True,
            )
        )
        for oc in out_cols:
            assert prec[oc] is None, f"Expected {oc} to be None when spot {col} is NaN"

    partial_mean = [dict(r) for r in rows]
    partial_mean[4]["mean"] = np.nan
    pmrec = dict(
        zip(
            REGION_ENRICHED,
            aggregate_enriched(("2023-07-01T00:00:00", 13354, 9912), partial_mean),
            strict=True,
        )
    )
    assert pmrec["mean_field_g"] is None

    # Quiet patch preserves NULL geometry/ratios/extrema
    quiet = dict(
        zip(REGION_ENRICHED, aggregate_enriched(("2023-07-01T00:00:00", 0, 1), []), strict=True)
    )
    assert quiet["spots"] == 0 and quiet["umbrae"] == 0 and quiet["unsplit_spots"] == 0
    assert quiet["area_msh"] == 0.0 and quiet["area_km2"] == 0.0
    assert quiet["quality_flags"] == "no_spots"
    assert quiet["largest_spot_fraction"] is None and quiet["lon_deg"] is None
    assert quiet["x_arcsec_min"] is None and quiet["mean_field_g"] is None

    # Parquet export when pyarrow is available
    pytest.importorskip("pyarrow")
    pq_cat = ssc.example(tmp_path / "pq", formats="parquet", columns="basic")
    pq_df = pd.read_parquet(pq_cat.out_dir / "regions_enriched.parquet")
    assert list(pq_df) == REGION_ENRICHED and pq_df.spots.tolist() == [1]
    assert (pq_cat.out_dir / "regions_enriched.parquet") in pq_cat.files
