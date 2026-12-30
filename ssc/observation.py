"""The data objects: ``HarpPatch`` and ``Observation``.

An :class:`Observation` is everything SSC needs for one moment in time: the
HMI continuum image, the HMI magnetogram and the HARP patches (the numbered
active regions with their bounding boxes). SunPy / AstroPy are imported only
when files are actually read, so ``import ssc`` stays light.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

log = logging.getLogger("ssc")

__all__ = ["HarpPatch", "Observation"]


# ---------------------------------------------------------------- time utils
def parse_jsoc_time(text) -> datetime:
    """Return a naive UTC datetime from a JSOC stamp such as ``2014.10.24_12:00:00_TAI``."""
    s = str(text).strip()
    is_tai = s.endswith("_TAI")
    for suffix in ("_TAI", "_UTC", "_UT", "Z"):
        if s.endswith(suffix):
            s = s.removesuffix(suffix)
            break
    s = s.replace("_", " ")
    rollover = False
    m = re.fullmatch(r"(.*\d{2}:\d{2}):60(\.\d+)?", s)
    if m:
        s = f"{m.group(1)}:59{m.group(2) or ''}"
        rollover = True
    for fmt in (
        "%Y.%m.%d %H:%M:%S.%f",
        "%Y.%m.%d %H:%M:%S",
        "%Y.%m.%d %H:%M",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
    ):
        try:
            stamp = datetime.strptime(s, fmt)
        except ValueError:
            continue
        if rollover:
            stamp += timedelta(seconds=1)
        if is_tai:
            from astropy.time import Time

            return Time(stamp, scale="tai").utc.to_datetime(leap_second_strict="silent")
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
def _parse_noaa_ars(raw) -> tuple[int, ...]:
    if raw is None or isinstance(raw, bool):
        return ()
    if isinstance(raw, (int, np.integer)):
        val = int(raw)
        return (val,) if val > 0 else ()
    if isinstance(raw, (list, tuple)):
        out: list[int] = []
        for item in raw:
            for val in _parse_noaa_ars(item):
                if val not in out:
                    out.append(val)
        return tuple(out)
    text = str(raw).strip()
    if not text or text.upper() in {"MISSING", "NAN", "NONE"}:
        return ()
    out = []
    for token in re.split(r"[,\s;]+", text):
        if not token:
            continue
        try:
            val = int(token)
        except ValueError:
            continue
        if val > 0 and val not in out:
            out.append(val)
    return tuple(out)


def _resolve_noaa(raw_ar, raw_ars=None) -> tuple[int, tuple[int, ...]]:
    try:
        ar = 0 if raw_ar is None or isinstance(raw_ar, bool) else int(raw_ar)
    except (TypeError, ValueError):
        ar = 0
    if ar <= 0:
        ar = 0
    ars = _parse_noaa_ars(raw_ars)
    if ar == 0 and ars:
        ar = ars[0]
    if ar > 0 and ar not in ars:
        ars = (ar, *ars) if ars else (ar,)
    return ar, ars


@dataclass
class HarpPatch:
    """One HARP (HMI Active Region Patch) at one time.

    Only patches with a NOAA number are used by SSC, which is what gives every
    sunspot group its name.

    Attributes:
        noaa: NOAA active-region number (`0` when unnumbered).
        harpnum: HMI Active Region Patch number.
        time: HARP record time (UTC `datetime`).
        bottom_left: Bounding-box lower-left `(x, y)` corner in raw HMI pixels.
        top_right: Bounding-box upper-right `(x, y)` corner in raw HMI pixels.
        bitmap: HMI bitmap array. Codes `33` and `34` identify members of this HARP.
        crota2: Orientation of the bitmap in degrees (`180` means inverted relative to north-up).
        geometry: Header metadata used for TAN projection alignment.
        noaa_ars: Tuple of all positive NOAA AR numbers associated with this HARP.
    """

    noaa: int
    harpnum: int
    time: datetime
    bottom_left: tuple
    top_right: tuple
    bitmap: np.ndarray = field(repr=False)
    crota2: float = 0.0
    geometry: dict = field(default_factory=dict, repr=False)
    noaa_ars: tuple[int, ...] = ()

    def __post_init__(self):
        ar, ars = _resolve_noaa(self.noaa, self.noaa_ars or None)
        self.noaa = ar
        self.noaa_ars = ars

    @classmethod
    def from_file(cls, path):
        """Read a HARP bitmap FITS file and return a `HarpPatch`."""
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
            noaa, noaa_ars = _resolve_noaa(get("NOAA_AR", 0), get("NOAA_ARS"))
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
                noaa_ars=noaa_ars,
            )

    @property
    def is_numbered(self) -> bool:
        """Return `True` if the HARP has a positive NOAA active-region number."""
        return self.noaa > 0

    def roi_and_mask(self, continuum):
        """Return inclusive bounds and registered mask for a prepared map."""
        from .alignment import align_harp

        return align_harp(self, continuum)[:3]


# --------------------------------------------------------------- Observation
@dataclass
class Observation:
    """Continuum image, magnetogram, and HARP patches for one moment in time.

    Build one with `ssc.download()`, `ssc.load()`, or directly from FITS files
    using `Observation.from_files()`.

    Attributes:
        time: Observation time (UTC `datetime`).
        continuum: Raw `sunpy.map.Map` continuum image.
        magnetogram: Raw `sunpy.map.Map` line-of-sight magnetogram.
        harps: List of `HarpPatch` objects matched to this exposure.
    """

    time: datetime
    continuum: object = field(repr=False)
    magnetogram: object = field(repr=False)
    harps: list = field(default_factory=list)
    _prepared: dict = field(default_factory=dict, init=False, repr=False, compare=False)

    def __repr__(self):
        numbered = [h.noaa for h in self.harps if h.is_numbered]
        return f"Observation(time={self.time:%Y-%m-%d %H:%M:%S}, numbered_regions={numbered})"

    @classmethod
    def from_files(cls, continuum, magnetogram, harp=()):
        """Build an `Observation` from continuum, magnetogram, and HARP FITS paths."""
        import sunpy.map

        c = sunpy.map.Map(str(continuum))
        m = sunpy.map.Map(str(magnetogram))
        harps = [HarpPatch.from_file(p) for p in harp]
        return cls(time=_map_time(c), continuum=c, magnetogram=m, harps=harps)

    def prepared(self):
        """Return `(continuum, magnetogram)` maps rotated and calibrated for detection (cached)."""
        key = "ssc-u-net-preprocessing-v2"
        if key not in self._prepared:
            from .preprocess import prepare_pair

            self._prepared.clear()  # keep at most one (large) copy
            self._prepared[key] = prepare_pair(self.continuum, self.magnetogram)
        return self._prepared[key]


def _map_time(smap) -> datetime:
    return smap.date.utc.to_datetime(leap_second_strict="silent")


# ------------------------------------------------------------ build helpers
def build_observations(
    continuum_files,
    magnetogram_files,
    harp_files,
    time_tolerance_s=60.0,
    harp_tolerance_s=720.0,
    *,
    quiet_times=(),
):
    """Pair files into :class:`Observation` objects by time.

    Continuum and magnetogram images are paired by nearest time (within
    ``time_tolerance_s``); each observation gets the HARP slot nearest to it
    (within ``harp_tolerance_s``; HARPs are produced every 12 minutes).
    Slots matching ``quiet_times`` (verified zero HARPs on valid
    ``hmi.M_720s``) are retained with an empty ``harps`` list.
    """
    import sunpy.map

    cont = [sunpy.map.Map(str(f)) for f in continuum_files]
    mag = [sunpy.map.Map(str(f)) for f in magnetogram_files]
    harps = [HarpPatch.from_file(f) for f in harp_files]

    cont_t = [_map_time(m) for m in cont]
    mag_t = [_map_time(m) for m in mag]
    quiet_tol = min(float(harp_tolerance_s), 360.0)
    out = []
    for i, j in pair_by_time(cont_t, mag_t, time_tolerance_s):
        slot = nearest_harps(harps, cont_t[i], harp_tolerance_s)
        if not slot:
            if quiet_times and any(
                abs((qt - cont_t[i]).total_seconds()) <= quiet_tol for qt in quiet_times
            ):
                out.append(
                    Observation(time=cont_t[i], continuum=cont[i], magnetogram=mag[j], harps=[])
                )
                continue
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
