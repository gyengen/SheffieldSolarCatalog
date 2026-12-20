"""Fetching HMI data from the JSOC (Stanford) and loading local files.

Three JSOC series are used:

* ``hmi.ic_45s``       continuum intensitygram, 45 s cadence
* ``hmi.m_45s``        line-of-sight magnetogram, 45 s cadence
* ``hmi.Mharp_720s``   HARP bitmaps (the numbered active regions), 12 min

JSOC requires a **registered e-mail address** for exports; register yours (free)
at http://jsoc.stanford.edu/ajax/register_email.html and pass it as ``email=``
or set ``JSOC_EMAIL`` or use ``ssc.configure(email=...)``.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from .configuration import preferences, settings
from .observation import build_observations, find_local_files

log = logging.getLogger("ssc")

DEFAULT_DATA_DIR = "ssc_data"
CONTINUUM_SERIES = "hmi.ic_45s"
MAGNETOGRAM_SERIES = "hmi.m_45s"
HARP_SERIES = "hmi.Mharp_720s"
HARP_CADENCE_MIN = 12


def to_datetime(value) -> datetime:
    """Accept ``datetime``, ``'2014-10-24 12:00'`` strings, or anything with
    ``to_datetime()`` (pandas / astropy)."""
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    elif hasattr(value, "to_datetime"):
        value = getattr(value, "utc", value).to_datetime()
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value
    text = str(value).strip()
    if text.endswith("Z") or "+" in text or (len(text) > 10 and "-" in text[10:]):
        return to_datetime(datetime.fromisoformat(text.replace("Z", "+00:00")))
    text = text.replace("T", " ")
    for fmt in (
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%Y.%m.%d_%H:%M:%S",
        "%Y.%m.%d_%H:%M",
        "%Y.%m.%d",
    ):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError(f"cannot understand the date/time {value!r}; use e.g. '2014-10-24 12:00'")


def jsoc_time_spec(start: datetime, end: datetime | None, cadence_min: int, single_min: int = 1):
    """JSOC time-slot string, e.g. ``2014.10.24_12:00:00_TAI/360m@60m``.

    A single time (``end=None``) asks for one record: a window of
    ``single_min`` minutes, which must be at least the series cadence. Times
    are supplied in UTC. Astropy applies the date-specific UTC to TAI offset.
    """
    from .planning import positive, sampling

    start, end = sampling(start, end, cadence_min)
    positive(single_min, "single_min", integer=True)
    if end is None:
        if single_min < 1:
            raise ValueError("single observation window must be positive")
        duration = int(single_min)
        query_cadence = int(single_min)
    else:
        if end <= start:
            raise ValueError("end must be after start")
        duration = max(round((end - start).total_seconds() / 60), 1)
        query_cadence = int(cadence_min)
    from astropy.time import Time

    tai = Time(start, scale="utc").tai.to_datetime()
    return f"{tai:%Y.%m.%d_%H:%M:%S}_TAI/{duration}m@{query_cadence}m"


@preferences("email", "data_dir")
def download(
    start,
    end=None,
    *,
    cadence=60,
    email=None,
    data_dir=DEFAULT_DATA_DIR,
    poll_seconds=10,
    max_wait_polls=60,
    harp_tolerance_minutes=HARP_CADENCE_MIN,
):
    """Download HMI observations and return them as :class:`Observation` objects.

    Parameters
    ----------
    start : datetime or str
        First time in UTC, e.g. ``"2014-10-24 12:00"``.
    end : datetime or str, optional
        End of the period. Leave out for a single observation at ``start``.
    cadence : int, default 60
        Minutes between observations (minimum 1).
    email : str, optional
        Your JSOC-registered e-mail (or set ``JSOC_EMAIL``).
    data_dir : path, default ``./ssc_data``
        Files are stored in ``<data_dir>/obs`` and ``<data_dir>/harp`` and can
        be re-read later with :func:`ssc.load` without downloading again.
    poll_seconds, max_wait_polls : how often / how long to wait for JSOC to
        prepare the export.
    harp_tolerance_minutes : maximum time offset between an observation and its
        HARP data.

    Returns
    -------
    list of :class:`Observation`, sorted by time. Observations with no HARP
    data in the tolerance window are skipped (with a log message).
    """
    from .planning import ancestor, sampling

    start, end = sampling(start, end, cadence, poll_seconds, max_wait_polls, harp_tolerance_minutes)
    data_dir = Path(data_dir).expanduser().resolve()
    ancestor(data_dir)
    files = _download_files(
        start,
        end,
        cadence=cadence,
        email=email,
        data_dir=data_dir,
        poll_seconds=poll_seconds,
        max_wait_polls=max_wait_polls,
    )
    observations = build_observations(
        files["continuum"],
        files["magnetogram"],
        files["harp"],
        harp_tolerance_s=harp_tolerance_minutes * 60.0,
    )
    log.info("built %d observation(s)", len(observations))
    return observations


def _download_files(start, end, *, cadence, email, data_dir, poll_seconds, max_wait_polls):
    """Export raw paths only. The caller decides when to decode the images."""
    if settings()["offline"]:
        raise RuntimeError(
            "Offline mode prevents JSOC downloads. Use ssc.load() or configure offline=False."
        )
    email = email or os.environ.get("JSOC_EMAIL")
    if not email:
        raise ValueError(
            "JSOC requires a registered e-mail address. Pass email='...' or "
            "set the JSOC_EMAIL environment variable. Register at "
            "http://jsoc.stanford.edu/ajax/register_email.html"
        )
    try:
        import drms
    except ImportError as exc:  # pragma: no cover
        raise ImportError("downloading needs the 'drms' package (pip install drms)") from exc

    t0 = to_datetime(start)
    t1 = to_datetime(end) if end is not None else None
    data_dir = Path(data_dir)
    obs_dir, harp_dir = data_dir / "obs", data_dir / "harp"
    obs_dir.mkdir(parents=True, exist_ok=True)
    harp_dir.mkdir(parents=True, exist_ok=True)

    queries = query_strings(t0, t1, cadence)

    client = drms.Client()
    files = {}
    for name, query in queries.items():
        folder = harp_dir if name == "harp" else obs_dir
        log.info("JSOC export: %s", query)
        request = client.export(query, method="url", protocol="fits", email=email)
        if (
            request.wait(
                timeout=poll_seconds * max_wait_polls,
                sleep=poll_seconds,
                retries_notfound=max_wait_polls,
            )
            is False
        ):
            raise TimeoutError(f"JSOC export timed out for {name}")
        table = request.download(str(folder))
        if table["download"].isna().any():
            raise OSError(f"incomplete JSOC download for {name}")
        files[name] = [Path(p) for p in table["download"].tolist()]
        log.info("downloaded %d %s file(s)", len(files[name]), name)

    return files


@preferences("data_dir")
def load(
    data_dir=DEFAULT_DATA_DIR, start=None, end=None, *, harp_tolerance_minutes=HARP_CADENCE_MIN
):
    """Load previously downloaded files from ``data_dir`` (no internet needed).

    Optionally restrict to ``start`` <= time <= ``end``.
    """
    from .planning import positive

    positive(harp_tolerance_minutes, "harp_tolerance_minutes", zero=True)
    cont, mag, harp = find_local_files(Path(data_dir).expanduser())
    if not cont or not mag or not harp:
        raise FileNotFoundError(
            f"no downloaded data found in {data_dir!s}: expected "
            "'obs/*.continuum.fits', 'obs/*.magnetogram.fits' and "
            "'harp/*.bitmap.fits'. Run ssc.download() first."
        )
    observations = build_observations(
        cont, mag, harp, harp_tolerance_s=harp_tolerance_minutes * 60.0
    )
    if start is not None:
        t = to_datetime(start)
        observations = [o for o in observations if o.time >= t]
    if end is not None:
        t = to_datetime(end)
        observations = [o for o in observations if o.time <= t]
    return observations


def query_strings(t0, t1, cadence):
    spec = jsoc_time_spec(t0, t1, int(cadence))
    harp_spec = jsoc_time_spec(
        t0, t1, max(int(cadence), HARP_CADENCE_MIN), single_min=HARP_CADENCE_MIN
    )
    return {
        "continuum": (f"{CONTINUUM_SERIES}[{spec}]"),
        "magnetogram": (f"{MAGNETOGRAM_SERIES}[{spec}]"),
        "harp": (f"{HARP_SERIES}[][{harp_spec}]{{bitmap}}"),
    }
