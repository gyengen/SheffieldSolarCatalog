"""Regression checks for scientific measurements, views and publication."""

import sqlite3

import numpy as np
import pandas as pd
import pytest

import ssc
from ssc.example import _run_example
from ssc.metrics import magnetic, morphology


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

