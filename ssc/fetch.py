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

import json
import logging
import math
import os
import re
import shutil
import tarfile
import tempfile
import time
import urllib.error
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from .configuration import preferences, settings
from .observation import build_observations, find_local_files

log = logging.getLogger("ssc")

DEFAULT_DATA_DIR = "ssc_data"
CONTINUUM_SERIES = "hmi.ic_45s"
MAGNETOGRAM_SERIES = "hmi.m_45s"
MAGNETOGRAM_720S_SERIES = "hmi.M_720s"
HARP_SERIES = "hmi.Mharp_720s"
HARP_CADENCE_MIN = 12
EXPORT_METHODS = ("url", "url-tar")
# Fail fast on poisoned JSOC exports returning empty/non-JSON status=4 bodies
# instead of polling until the full batch deadline (e.g. 40 min at 15 s cadence).
MAX_EMPTY_JSON_POLLS = 6
QUIET_SLOTS_FILENAME = ".quiet_slots.json"
_TAI_STAMP_RE = re.compile(r"\.(\d{8}_\d{6}_TAI)\.")


def _load_quiet_slots(data_dir: Path) -> list[datetime]:
    qpath = Path(data_dir) / "harp" / QUIET_SLOTS_FILENAME
    if not qpath.is_file():
        return []
    raw = json.loads(qpath.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        return []
    return [datetime.fromisoformat(str(s)) for s in raw if s]


def _confirm_quiet_harps(
    client,
    t0: datetime,
    t1: datetime | None,
    cadence: int,
    harp_dir: Path,
    harp_files: list[Path],
) -> list[str]:
    """Verify slots with zero HARP bitmaps against valid hmi.M_720s records."""
    query_fn = getattr(client, "query", None)
    if not callable(query_fn):
        return []
    from .planning import count

    step = max(int(cadence), HARP_CADENCE_MIN)
    expected = 1 if t1 is None else count(t0, t1, step)
    if t1 is None and harp_files:
        return []
    seen_stamps = {
        m.group(1) for p in harp_files if (m := _TAI_STAMP_RE.search(Path(p).name)) is not None
    }
    if len(seen_stamps) >= expected:
        return []
    try:
        from .observation import parse_jsoc_time

        harp_spec = jsoc_time_spec(t0, t1, step, single_min=HARP_CADENCE_MIN)
        m720 = query_fn(f"{MAGNETOGRAM_720S_SERIES}[{harp_spec}]", key="T_REC,QUALITY")
        if m720 is None or len(m720) == 0 or "T_REC" not in m720 or "QUALITY" not in m720:
            return []
        valid_trec: set[str] = set()
        for trec, qual in zip(m720["T_REC"], m720["QUALITY"], strict=False):
            if trec is None or not str(trec).strip():
                continue
            is_zero = qual in (0, "0", "0x00000000") or (
                isinstance(qual, (int, float))
                and not isinstance(qual, bool)
                and not math.isnan(qual)
                and int(qual) == 0
            )
            if is_zero:
                valid_trec.add(str(trec).strip())
        if not valid_trec:
            return []
        mharp = query_fn(f"{HARP_SERIES}[][{harp_spec}]", key="T_REC")
        active_trec = (
            set()
            if mharp is None or len(mharp) == 0 or "T_REC" not in mharp
            else {str(x).strip() for x in mharp["T_REC"] if x is not None and str(x).strip()}
        )
        quiet_utc = sorted(parse_jsoc_time(t).isoformat() for t in (valid_trec - active_trec))
        if quiet_utc:
            qpath = harp_dir / QUIET_SLOTS_FILENAME
            existing: list[str] = []
            if qpath.is_file():
                loaded = json.loads(qpath.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    existing = [str(x) for x in loaded if x]
            merged = sorted(set(existing) | set(quiet_utc))
            tmp_path: Path | None = None
            try:
                with tempfile.NamedTemporaryFile(
                    dir=harp_dir,
                    prefix=".ssc-quiet-",
                    mode="w",
                    encoding="utf-8",
                    delete=False,
                ) as fh:
                    tmp_path = Path(fh.name)
                    json.dump(merged, fh, indent=2)
                    fh.write("\n")
                os.replace(tmp_path, qpath)
                tmp_path = None
            finally:
                if tmp_path is not None:
                    tmp_path.unlink(missing_ok=True)
        return quiet_utc
    except Exception as exc:
        log.warning("Could not verify hmi.M_720s quiet-Sun coverage (%s)", exc)
        return []


def _wait_for_export(
    request,
    name: str,
    *,
    timeout: float,
    sleep: float,
    retries_notfound: int,
    max_empty_json: int = MAX_EMPTY_JSON_POLLS,
):
    """Wait for a JSOC export while retrying transient polling errors until ``timeout``."""
    deadline = time.monotonic() + timeout
    empty_streak = 0
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(f"JSOC export timed out for {name}")
        try:
            ready = request.wait(
                timeout=remaining,
                sleep=sleep,
                retries_notfound=retries_notfound,
            )
        except Exception as exc:
            # drms wraps an empty/non-JSON poll response as DrmsExportError
            # ("Expecting value ... [status=4]"); a real bad query must still raise.
            empty_json = type(exc).__name__ == "DrmsExportError" and (
                "Expecting value" in str(exc) or "JSONDecodeError" in str(exc)
            )
            if not (
                empty_json
                or isinstance(exc, (urllib.error.URLError, TimeoutError, ConnectionResetError))
            ):
                raise
            if isinstance(exc, urllib.error.HTTPError) and exc.code not in (
                429,
                500,
                502,
                503,
                504,
            ):
                raise
            if empty_json:
                empty_streak += 1
                if empty_streak >= max_empty_json:
                    raise TimeoutError(
                        f"JSOC export returned {empty_streak} consecutive empty JSON polls for {name}"
                    ) from exc
            else:
                empty_streak = 0
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"JSOC export timed out for {name}") from exc
            delay = min(float(sleep), remaining)
            log.warning(
                "Transient JSOC poll error for %s (%s); retrying in %.0f s",
                name,
                exc,
                delay,
            )
            time.sleep(delay)
            continue
        if ready is False:
            raise TimeoutError(f"JSOC export timed out for {name}")
        return


def validate_export_method(export_method: str) -> str:
    """Validate the JSOC export transport method."""
    if export_method not in EXPORT_METHODS:
        raise ValueError("export_method must be 'url' or 'url-tar'")
    return export_method


def _extract_tar_fits(tar_path: Path, target_dir: Path) -> list[Path]:
    """Safely extract regular ``.fits`` files from a JSOC tar archive into ``target_dir``."""
    root = target_dir.resolve()
    approved: list[tuple[tarfile.TarInfo, Path]] = []
    seen: set[str] = set()
    with tarfile.open(tar_path, "r:*") as archive:
        for member in archive.getmembers():
            raw_name = member.name.replace("\\", "/")
            pure = PurePosixPath(raw_name)
            has_drive = len(raw_name) >= 2 and raw_name[1] == ":" and raw_name[0].isalpha()
            if pure.is_absolute() or ".." in pure.parts or has_drive:
                raise ValueError(f"unsafe archive member {member.name!r}")
            if member.isdir():
                continue
            if not member.isfile():
                raise ValueError(f"unsafe archive member {member.name!r}")
            filename = pure.name
            if not filename.lower().endswith(".fits"):
                continue
            if filename in seen:
                raise ValueError(f"duplicate FITS filename {filename!r} in archive")
            seen.add(filename)
            dest = (root / filename).resolve()
            if dest.parent != root:
                raise ValueError(f"unsafe archive member {member.name!r}")
            approved.append((member, dest))

        extracted: list[Path] = []
        for member, dest in approved:
            source = archive.extractfile(member)
            if source is None:
                raise ValueError(f"cannot read archive member {member.name!r}")
            tmp_path: Path | None = None
            try:
                with (
                    source,
                    tempfile.NamedTemporaryFile(
                        dir=root, prefix=".ssc-", suffix=".part", delete=False
                    ) as out,
                ):
                    tmp_path = Path(out.name)
                    shutil.copyfileobj(source, out)
                os.replace(tmp_path, dest)
                tmp_path = None
            finally:
                if tmp_path is not None:
                    tmp_path.unlink(missing_ok=True)
            extracted.append(dest)
    return extracted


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
    export_method="url",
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
    export_method : ``"url"`` or ``"url-tar"``, default ``"url"``
        JSOC export transport. ``"url-tar"`` requests one temporary tar archive
        per series, safely extracts ``.fits`` files into ``obs/`` or ``harp/``,
        and deletes the archive immediately (uses ~2× batch disk space briefly).

    Returns
    -------
    list of :class:`Observation`, sorted by time. Observations with no HARP
    data in the tolerance window are skipped (with a log message).
    """
    from .planning import ancestor, sampling

    start, end = sampling(start, end, cadence, poll_seconds, max_wait_polls, harp_tolerance_minutes)
    validate_export_method(export_method)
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
        export_method=export_method,
    )
    observations = build_observations(
        files["continuum"],
        files["magnetogram"],
        files["harp"],
        harp_tolerance_s=harp_tolerance_minutes * 60.0,
        quiet_times=_load_quiet_slots(data_dir),
    )
    log.info("built %d observation(s)", len(observations))
    return observations


def _download_files(
    start,
    end,
    *,
    cadence,
    email,
    data_dir,
    poll_seconds,
    max_wait_polls,
    export_method="url",
    series=None,
):
    """Export raw paths only. The caller decides when to decode the images.

    ``series`` optionally restricts the export to a subset of ``query_strings``
    keys; skipped series map to ``[]``.
    """
    validate_export_method(export_method)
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
    selected = tuple(queries) if series is None else tuple(series)
    if not selected or any(name not in queries for name in selected):
        raise ValueError(f"series must be a non-empty subset of {tuple(queries)}")

    client = drms.Client()
    files = {name: [] for name in queries}
    for name in selected:
        query = queries[name]
        folder = harp_dir if name == "harp" else obs_dir
        log.info("JSOC export (%s): %s", export_method, query)
        request = client.export(query, method=export_method, protocol="fits", email=email)
        _wait_for_export(
            request,
            name,
            timeout=poll_seconds * max_wait_polls,
            sleep=poll_seconds,
            retries_notfound=max_wait_polls,
        )
        if export_method == "url-tar":
            with tempfile.TemporaryDirectory(dir=folder, prefix=".ssc-tar-") as tmp_dir:
                table = request.download(tmp_dir)
                if table["download"].isna().any():
                    raise OSError(f"incomplete JSOC download for {name}")
                tar_paths = [Path(p) for p in table["download"].tolist()]
                if not tar_paths:
                    files[name] = []
                elif len(tar_paths) != 1:
                    raise OSError(f"expected one tar archive for {name}, got {len(tar_paths)}")
                else:
                    files[name] = _extract_tar_fits(tar_paths[0], folder)
        else:
            table = request.download(str(folder))
            if table["download"].isna().any():
                raise OSError(f"incomplete JSOC download for {name}")
            files[name] = [Path(p) for p in table["download"].tolist()]
        log.info("downloaded %d %s file(s)", len(files[name]), name)
        if name == "harp":
            _confirm_quiet_harps(client, t0, t1, cadence, harp_dir, files["harp"])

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
    root = Path(data_dir).expanduser()
    cont, mag, harp = find_local_files(root)
    quiet_times = _load_quiet_slots(root)
    if not cont or not mag or (not harp and not quiet_times):
        raise FileNotFoundError(
            f"no downloaded data found in {data_dir!s}: expected "
            "'obs/*.continuum.fits', 'obs/*.magnetogram.fits' and "
            "'harp/*.bitmap.fits'. Run ssc.download() first."
        )
    observations = build_observations(
        cont,
        mag,
        harp,
        harp_tolerance_s=harp_tolerance_minutes * 60.0,
        quiet_times=quiet_times,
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
