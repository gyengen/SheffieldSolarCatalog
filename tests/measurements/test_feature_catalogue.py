import sqlite3
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

import ssc
from ssc import detect, neural
from ssc.fetch import jsoc_time_spec, to_datetime
from ssc.io import write_sqlite
from ssc.measure import spot_area, spot_statistics
from ssc.observation import nearest_harps, pair_by_time, parse_jsoc_time


def test_disk_edge_hole_and_noise(request):
    mask = np.ones((7, 11), bool)
    mask[2:4, 3:5] = False
    mask[:, 8:] = False
    mask[-1, -1] = True
    lines, labels = detect.components(mask)
    assert len(lines) == 1
    np.testing.assert_array_equal(lines[0][0], lines[0][-1])
    request.node.user_properties.append(("Labelled pixels", int(np.count_nonzero(labels))))
    assert np.count_nonzero(labels) == 52
    assert not labels[2, 3] and not labels[-1, -1]


def test_parent_ids():
    cores = np.array([[1, 0, 2, 0, 3]])
    spots = np.array([[1, 1, 1, 0, 2]])
    assert detect.umbra_parent_ids(cores, spots) == [1, 1, 2]
    with pytest.raises(ValueError):
        detect.umbra_parent_ids(cores, spots * 0)


def test_refinement():
    values = np.ones((22, 22))
    outer = np.zeros_like(values, dtype=bool)
    outer[3:19, 3:19] = True
    values[8:14, 8:14] = 0.1
    values[:2] = -10
    mask, outlines = detect.find_umbrae(values, outer)
    assert len(outlines) == 1 and mask[10, 10]
    assert not mask[~outer].any()
    assert not detect.find_umbrae(np.ones_like(values), outer)[0].any()


def test_missing_measurements():
    data = np.full((3, 3), np.nan)
    mask = np.ones_like(data, bool)
    assert np.isnan(spot_statistics(data, mask)["sum"])
    assert np.isnan(spot_area(data, mask)["area_msh"])


def test_sqlite_migration(tmp_path):
    path = tmp_path / "db"
    write_sqlite(pd.DataFrame(dict(spot_key=["old"], spot_id=[1])), path)
    df = pd.DataFrame(
        dict(spot_key=["new"], spot_id=[np.int64(2)], parent_spot_id=[1], time=[pd.NaT])
    )
    for _ in range(2):
        write_sqlite(df, path)
    with sqlite3.connect(path) as db:
        assert db.execute(
            "SELECT spot_key,parent_spot_id,time FROM spots ORDER BY spot_key"
        ).fetchall() == [("new", 1, None), ("old", None, None)]
    with pytest.raises(ValueError):
        write_sqlite(pd.concat([df, df]), path)


def test_empty_catalog(tmp_path):
    files = ssc.Catalog([]).save(tmp_path, formats=["png", "csv", "sqlite"], full_disk=True)
    assert len(files) == 2
    assert pd.read_csv(tmp_path / "catalog.csv").empty
    with pytest.raises(ValueError):
        ssc.Catalog([]).save(tmp_path, formats="unknown")


def test_time_scales(tmp_path):
    import sunpy.map
    from astropy.io import fits

    from ssc.observation import _map_time

    utc = datetime(2023, 7, 1, 11, 59, 23)
    assert parse_jsoc_time("2023.07.01_12:00:00_TAI") == utc
    assert parse_jsoc_time("2015-06-30T23:59:60Z") == datetime(2015, 7, 1, 0, 0, 0)
    assert parse_jsoc_time("2015-06-30T23:59:60.200Z") == datetime(2015, 7, 1, 0, 0, 0, 200000)
    assert parse_jsoc_time("2015.06.30_23:59:60_UTC") == datetime(2015, 7, 1, 0, 0, 0)
    assert parse_jsoc_time("2014.10.24_11:59:60_TAI") == datetime(2014, 10, 24, 11, 59, 25)
    assert parse_jsoc_time("2015.07.01_00:00:35.200_TAI") == datetime(2015, 7, 1, 0, 0, 0, 200000)
    with pytest.raises(ValueError):
        parse_jsoc_time("2015-06-30T23:59:61Z")
    hdr = fits.Header(
        dict(
            CTYPE1="HPLN-TAN",
            CTYPE2="HPLT-TAN",
            CUNIT1="arcsec",
            CUNIT2="arcsec",
            CRPIX1=1.0,
            CRPIX2=1.0,
            CDELT1=0.5,
            CDELT2=0.5,
            CRVAL1=0.0,
            CRVAL2=0.0,
        )
    )
    hdr["DATE-OBS"] = "2015-06-30T23:59:60.200Z"
    assert _map_time(sunpy.map.Map(np.zeros((2, 2), dtype=np.float32), hdr)) == parse_jsoc_time(
        "2015-06-30T23:59:60.200Z"
    )
    assert jsoc_time_spec(utc, None, 60) == "2023.07.01_12:00:00_TAI/1m@1m"
    assert to_datetime("2023-07-01T11:59:23") == utc
    assert pair_by_time([utc, utc], [utc], 0) == [(0, 0)]
    assert nearest_harps([], utc, 60) == []
    with pytest.raises(ValueError):
        jsoc_time_spec(utc, utc, 60)


def test_harp_noaa_ars_fallback_and_sentinel(tmp_path):
    from astropy.io import fits

    from ssc.observation import HarpPatch

    def write_harp(name, noaa_ar, noaa_ars):
        path = tmp_path / name
        hdr = fits.Header(
            dict(
                CRPIX1=10,
                CRPIX2=10,
                CRSIZE1=4,
                CRSIZE2=4,
                NOAA_AR=noaa_ar,
                NOAA_ARS=noaa_ars,
                HARPNUM=24,
                CROTA2=0.0,
            )
        )
        hdr["T_REC"] = "2014.10.24_12:00:00_TAI"
        fits.writeto(path, np.full((4, 4), 34, dtype=np.uint8), hdr, overwrite=True)
        return path

    multi = HarpPatch.from_file(write_harp("multi.fits", 13354, "13351,13354"))
    assert multi.noaa == 13354
    assert multi.noaa_ars == (13351, 13354)
    assert multi.is_numbered is True

    fb_zero = HarpPatch.from_file(write_harp("fb_zero.fits", 0, "11072,11073"))
    assert fb_zero.noaa == 11072
    assert fb_zero.noaa_ars == (11072, 11073)
    assert fb_zero.is_numbered is True

    fb_sentinel = HarpPatch.from_file(write_harp("fb_sent.fits", -2147483648, "11072,11073"))
    assert fb_sentinel.noaa == 11072
    assert fb_sentinel.noaa_ars == (11072, 11073)
    assert fb_sentinel.is_numbered is True

    quiet = HarpPatch.from_file(write_harp("quiet.fits", -2147483648, "MISSING"))
    assert quiet.noaa == 0
    assert quiet.noaa_ars == ()
    assert quiet.is_numbered is False


def test_checkpoint(tmp_path, monkeypatch):
    import hashlib

    path = tmp_path / "weights"
    monkeypatch.setenv("SSC_UNET_CHECKPOINT", str(path))
    monkeypatch.setenv("SSC_UNET_MODEL_URL", "")
    with pytest.raises(RuntimeError):
        neural.ensure_checkpoint()
    path.write_bytes(b"fixture")
    monkeypatch.setenv("SSC_UNET_MODEL_SHA256", hashlib.sha256(b"fixture").hexdigest())
    assert neural.ensure_checkpoint() == path
    path.write_bytes(b"damaged")
    with pytest.raises(ValueError):
        neural.ensure_checkpoint()


def test_style_and_public_api():
    assert ssc.PlotStyle().replace(png_dpi=200).png_dpi == 200
    assert "ContourParams" not in ssc.__all__
    with pytest.raises(TypeError):
        ssc.PlotStyle().replace(sigma=2)
    assert not ssc.contour([])
