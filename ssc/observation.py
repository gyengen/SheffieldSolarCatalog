"""The data objects: ``HarpPatch`` and ``Observation``.

An :class:`Observation` is everything SSC needs for one moment in time: the
HMI continuum image, the HMI magnetogram and the HARP patches (the numbered
active regions with their bounding boxes). SunPy / AstroPy are imported only
when files are actually read, so ``import ssc`` stays light.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np

log = logging.getLogger("ssc")

__all__ = ["HarpPatch", "Observation"]


# ---------------------------------------------------------------- time utils
def parse_jsoc_time(text) -> datetime:
    """Return a naive UTC datetime from a JSOC stamp such as ``2014.10.24_12:00:00_TAI``."""
    s = str(text).strip()
    is_tai = s.endswith("_TAI")
    for suffix in ("_TAI", "_UTC", "_UT"):
        s = s.removesuffix(suffix)
    s = s.replace("_", " ")
    for fmt in (
        "%Y.%m.%d %H:%M:%S.%f",
        "%Y.%m.%d %H:%M:%S",
        "%Y.%m.%d %H:%M",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
    ):
        try:
            stamp = datetime.strptime(s, fmt)
        except ValueError:
            continue
        if is_tai:
            from astropy.time import Time

            return Time(stamp, scale="tai").utc.to_datetime()
        return stamp
    raise ValueError(f"cannot parse time {text!r}")


def pair_by_time(times_a, times_b, tolerance_s):
    """Pair each time in ``times_a`` with the nearest unused one in ``times_b``.

    Returns a list of ``(i, j)`` index pairs whose time difference is at most
    ``tolerance_s`` seconds, in the order of ``times_a``.
    """
    used, pairs = set(), []
    for i, ta in enumerate(times_a):
        best, best_dt = None, None
        for j, tb in enumerate(times_b):
            if j in used:
                continue
            dt = abs((ta - tb).total_seconds())
            if dt <= tolerance_s and (best_dt is None or dt < best_dt):
                best, best_dt = j, dt
        if best is not None:
            used.add(best)
            pairs.append((i, best))
    return pairs


def nearest_harps(harps, time, tolerance_s):
    """The HARP patches recorded closest to ``time`` (one time slot only)."""
    if not harps:
        return []
    stamps = sorted({h.time for h in harps})
    best = min(stamps, key=lambda t: abs((t - time).total_seconds()))
    if abs((best - time).total_seconds()) > tolerance_s:
        return []
    return [h for h in harps if h.time == best]


# ----------------------------------------------------------------- HarpPatch
@dataclass
class HarpPatch:
    """One HARP (HMI Active Region Patch) at one time.

    Only patches with a NOAA number are used by SSC, which is what gives every
    sunspot group its name.

    Attributes
    ----------
    noaa, harpnum : NOAA active-region number and HARP number.
    time : HARP record time.
    bottom_left, top_right : bounding box ``(x, y)`` in the *raw* HMI pixel
        frame, as stored in the HARP header.
    bitmap : the HARP bitmap. SSC retains codes >1, including patch membership.
    crota2 : orientation of the bitmap (degrees); 180 means the raw image is
        upside down relative to the prepared (north-up) images.
    """

    noaa: int
    harpnum: int
    time: datetime
    bottom_left: tuple
    top_right: tuple
    bitmap: np.ndarray = field(repr=False)
    crota2: float = 0.0
    geometry: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_file(cls, path):
        from astropy.io import fits

        with fits.open(path, do_not_scale_image_data=True) as hdul:
            hdu = next((h for h in hdul if h.data is not None), None)
            if hdu is None:
                raise ValueError(f"{path}: no image data in HARP file")
            hdr, data = hdu.header, np.array(hdu.data)

            # header keys live in the image HDU, but fall back to the primary
            def get(key, default=None):
                return hdr.get(key, hdul[0].header.get(key, default))

            # Apply FITS scaling explicitly. Integer BLANK is background,
            # and cannot be represented by NaN in a byte bitmap.
            blank = get("BLANK")
            missing = (data == blank) if blank is not None else ~np.isfinite(data)
            data = data.astype(float) * get("BSCALE", 1) + get("BZERO", 0)
            data[missing] = 0
            noaa = int(get("NOAA_AR", 0) or 0)
            x0, y0 = int(get("CRPIX1")), int(get("CRPIX2"))
            nx, ny = int(get("CRSIZE1")), int(get("CRSIZE2"))
            t = get("T_REC") or get("DATE-OBS")
            return cls(
                noaa=noaa,
                harpnum=int(get("HARPNUM", 0)),
                time=parse_jsoc_time(t),
                bottom_left=(x0, y0),
                top_right=(x0 + nx - 1, y0 + ny - 1),
                geometry={
                    k: get(k)
                    for k in (
                        "IMCRPIX1",
                        "IMCRPIX2",
                        "IMCRVAL1",
                        "IMCRVAL2",
                        "CDELT1",
                        "CDELT2",
                        "CRVAL1",
                        "CRVAL2",
                        "CROTA2",
                    )
                },
                bitmap=data,
                crota2=float(get("CROTA2", 0.0)),
            )

    @property
    def is_numbered(self) -> bool:
        return self.noaa != 0

    def roi_and_mask(self, continuum):
        """Return inclusive bounds and registered mask for a prepared map."""
        from .alignment import align_harp

        return align_harp(self, continuum)[:3]


# --------------------------------------------------------------- Observation
@dataclass
class Observation:
    """Continuum + magnetogram + HARP patches for one moment in time.

    Build one with :func:`ssc.download`, :func:`ssc.load`, or directly from
    files::

        obs = ssc.Observation.from_files(
            continuum="hmi.ic_45s....continuum.fits",
            magnetogram="hmi.m_45s....magnetogram.fits",
            harp=["hmi.Mharp_720s.1234....bitmap.fits", ...])

    Attributes
    ----------
    time : observation time (UTC datetime).
    continuum, magnetogram : ``sunpy.map.Map`` objects (raw, unprepared).
    harps : list of :class:`HarpPatch`.
    """

    time: datetime
    continuum: object = field(repr=False)
    magnetogram: object = field(repr=False)
    harps: list = field(default_factory=list)
    _prepared: dict = field(default_factory=dict, repr=False, compare=False)

    def __repr__(self):
        numbered = [h.noaa for h in self.harps if h.is_numbered]
        return f"Observation(time={self.time:%Y-%m-%d %H:%M:%S}, numbered_regions={numbered})"

    @classmethod
    def from_files(cls, continuum, magnetogram, harp=()):
        import sunpy.map

        c = sunpy.map.Map(str(continuum))
        m = sunpy.map.Map(str(magnetogram))
        harps = [HarpPatch.from_file(p) for p in harp]
        return cls(time=_map_time(c), continuum=c, magnetogram=m, harps=harps)

    def prepared(self):
        """``(continuum, magnetogram)`` ready for detection (cached)."""
        key = "ssc-u-net-preprocessing-v2"
        if key not in self._prepared:
            from .preprocess import prepare_pair

            self._prepared.clear()  # keep at most one (large) copy
            self._prepared[key] = prepare_pair(self.continuum, self.magnetogram)
        return self._prepared[key]


def _map_time(smap) -> datetime:
    return smap.date.utc.to_datetime()


# ------------------------------------------------------------ build helpers
def build_observations(
    continuum_files, magnetogram_files, harp_files, time_tolerance_s=60.0, harp_tolerance_s=720.0
):
    """Pair files into :class:`Observation` objects by time.

    Continuum and magnetogram images are paired by nearest time (within
    ``time_tolerance_s``); each observation gets the HARP slot nearest to it
    (within ``harp_tolerance_s``; HARPs are produced every 12 minutes).
    """
    import sunpy.map

    cont = [sunpy.map.Map(str(f)) for f in continuum_files]
    mag = [sunpy.map.Map(str(f)) for f in magnetogram_files]
    harps = [HarpPatch.from_file(f) for f in harp_files]

    cont_t = [_map_time(m) for m in cont]
    mag_t = [_map_time(m) for m in mag]
    out = []
    for i, j in pair_by_time(cont_t, mag_t, time_tolerance_s):
        slot = nearest_harps(harps, cont_t[i], harp_tolerance_s)
        if not slot:
            log.warning("no HARP data within %.0f s of %s; skipping", harp_tolerance_s, cont_t[i])
            continue
        out.append(Observation(time=cont_t[i], continuum=cont[i], magnetogram=mag[j], harps=slot))
    out.sort(key=lambda o: o.time)
    return out


def find_local_files(data_dir):
    """Previously downloaded files under ``data_dir`` (by JSOC file naming)."""
    d = Path(data_dir)
    return (
        sorted((d / "obs").glob("*.continuum.fits")),
        sorted((d / "obs").glob("*.magnetogram.fits")),
        sorted((d / "harp").glob("*.bitmap.fits")),
    )
