"""Offline example with generated FITS inputs and a known whole-spot mask."""

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

START = datetime(2023, 7, 1, 12)


def _fixture(folder, when=START, *, case="standard"):
    from astropy.io import fits
    from astropy.time import Time

    for sub in ("obs", "harp"):
        (folder / sub).mkdir(exist_ok=True, parents=True)
    y, x = np.mgrid[:96, :96]
    radius = np.hypot(x - 48, y - 48)
    intensity = np.where(radius < 15, 65.0, 100.0)
    intensity[radius < 6] = 12.0
    if case == "unsplit":
        intensity[radius < 15] = 65.0
    if case == "quiet":
        intensity.fill(100.0)
    if case == "crowded":
        for u in range(26, 75, 15):
            for v in range(26, 75, 15):
                r = np.hypot(x - u, y - v)
                intensity[r < 7] = 65.0
                intensity[r < 3] = 12.0
    field = (x - 48) * 10.0
    if case == "missing":
        field[48, 49] = np.nan
        intensity[47, 47] = np.nan
    tai = Time(when, scale="utc").tai.to_datetime()
    base = f"synthetic.{when:%Y%m%d_%H%M%S}"
    hdr = fits.Header(
        dict(
            TELESCOP="SDO/HMI",
            INSTRUME="HMI",
            DETECTOR="HMI",
            WAVELNTH=6173,
            WAVEUNIT="angstrom",
            CTYPE1="HPLN-TAN",
            CTYPE2="HPLT-TAN",
            CUNIT1="arcsec",
            CUNIT2="arcsec",
            CRPIX1=48.5,
            CRPIX2=48.5,
            CDELT1=0.5,
            CDELT2=0.5,
            CRVAL1=0.0,
            CRVAL2=0.0,
            CROTA2=0.0,
            DSUN_OBS=149597870700.0,
            RSUN_OBS=959.23,
            RSUN_REF=695700000.0,
            HGLN_OBS=0.0,
            HGLT_OBS=3.0,
            CRLN_OBS=200.0,
            CRLT_OBS=3.0,
            T_REC=f"{tai:%Y.%m.%d_%H:%M:%S}_TAI",
            QUALITY=0,
            SYNTHET=True,
        )
    )
    hdr["DATE-OBS"] = when.isoformat()
    for kind, data, unit in (("continuum", intensity, "DN/s"), ("magnetogram", field, "G")):
        hdr["BUNIT"] = unit
        path = folder / "obs" / f"{base}.{kind}.fits"
        if not path.exists():
            fits.writeto(path, data.astype(np.float32), hdr, checksum=True)
    hdr.update(
        dict(
            CRPIX1=16,
            CRPIX2=16,
            CRSIZE1=64,
            CRSIZE2=64,
            IMCRPIX1=48.5,
            IMCRPIX2=48.5,
            IMCRVAL1=0.0,
            IMCRVAL2=0.0,
            CRVAL1=-15.75,
            CRVAL2=-15.75,
            NOAA_AR=0 if case == "unnumbered" else 19999,
            HARPNUM=9999,
            BUNIT="1",
            ARM_QUAL=0,
        )
    )
    for i in range(2 if case == "overlap" else 1):
        hdr["HARPNUM"] = 9999 + i
        path = folder / "harp" / f"{base}.{i}.bitmap.fits"
        if not path.exists():
            fits.writeto(path, np.full((64, 64), 34, dtype=np.uint8), hdr, checksum=True)


def _predict(data, **kwargs):
    return (
        data < 85,
        None,
        dict(architecture="SYNTHETIC fixture threshold. No trained model.", device="cpu"),
    )


def example(
    out_dir="ssc_example",
    *,
    formats=("csv", "sqlite", "png"),
    resume=True,
    style=None,
    columns="basic",
    include_regions=True,
    extrapolation=False,
    progress=None,
):
    """Generate one synthetic spot. Runs the normal pipeline except JSOC and U-Net."""
    return _run_example(
        out_dir,
        formats,
        resume,
        style,
        ["standard"],
        columns,
        include_regions,
        extrapolation,
        progress,
    )


def _run_example(
    out_dir,
    formats,
    resume,
    style,
    cases,
    columns="basic",
    include_regions=True,
    extrapolation=False,
    progress=None,
):
    from .planning import plan
    from .streaming import destination, run_streaming

    # Select a fresh location before creating raw inputs. Otherwise those
    # inputs would themselves force another nested run on a clean replay.
    folder = destination(Path(out_dir).expanduser().resolve(), resume)
    raw = folder / "synthetic_inputs"
    opts = plan(
        START,
        START + timedelta(hours=len(cases)),
        data_dir=raw,
        out_dir=folder,
        local=True,
        formats=formats,
        progress=progress,
        columns=columns,
        include_regions=include_regions,
        extrapolation=extrapolation,
        style=style,
        device="cpu",
        resume=True,
        strict=True,
    )
    for i, case in enumerate(cases):
        _fixture(raw, START + timedelta(hours=i), case=case)
    return run_streaming(**opts._options, _predictor=_predict, _cases=cases)
