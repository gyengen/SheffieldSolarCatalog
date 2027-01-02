"""Index small FITS headers on disk, then match one record per requested UTC slot."""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from . import fetch, neural
from .observation import Observation, parse_jsoc_time
from .planning import count

BATCH_SIZE = 24
PAIR_SECONDS = 60
SLOT_SECONDS = 45
SERIES = {
    "continuum": fetch.CONTINUUM_SERIES,
    "magnetogram": fetch.MAGNETOGRAM_SERIES,
    "harp": fetch.HARP_SERIES,
}
GOOD = ("detections", "no_spots", "no_numbered_harp")
MISSING = ("missing_continuum", "missing_magnetogram", "missing_harp")


def fingerprint(path):
    path = Path(path).resolve()
    stat = path.stat()
    return [str(path), stat.st_size, stat.st_mtime_ns]


def describe(path, kind):
    """Read the image header without decompressing its pixels."""
    from astropy.io import fits

    with fits.open(path, memmap=False, do_not_scale_image_data=True) as hdus:
        h = next((hdu.header for hdu in hdus if hdu.header.get("NAXIS", 0) >= 2), None)
        if h is None:
            raise ValueError(f"No image HDU in {Path(path).name}")

        def get(key):
            return h.get(key, hdus[0].header.get(key))

        meta = {
            k: get(k)
            for k in (
                "T_REC",
                "T_OBS",
                "DATE-OBS",
                "QUALITY",
                "ARM_QUAL",
                "HARPNUM",
                "NOAA_AR",
                "NOAA_ARS",
                "NOAA_NUM",
                "BUNIT",
                "TIMESYS",
                "RECNUM",
                "CAMERA",
            )
        }
        meta["DATE-OBS"] = meta["DATE-OBS"] or get("DATE_OBS")
        exposure = meta["DATE-OBS"] or meta["T_OBS"] or meta["T_REC"]
        nominal = meta["T_REC"] or exposure
        if not nominal:
            raise ValueError(f"missing HMI timestamp in {Path(path).name}")
        stamp = parse_jsoc_time(nominal if kind == "harp" else exposure)
        slot = parse_jsoc_time(nominal)
        meta["scales"] = {
            k: ("TAI" if str(meta[k]).endswith("_TAI") else "UTC")
            for k in ("T_REC", "T_OBS", "DATE-OBS")
            if meta[k]
        }
        meta.update(
            series=SERIES[kind],
            segment="bitmap" if kind == "harp" else kind,
            record_utc=slot.isoformat(),
            time_utc=stamp.isoformat(),
        )
        return [*fingerprint(path), neural._sha256(Path(path)), meta]


def portable(source, requested=None):
    if source is None:
        return None
    path, size, _, digest, meta = source
    result = dict(meta, file=Path(path).name, bytes=size, sha256=digest)
    if requested is not None:
        result["offset_seconds"] = (
            datetime.fromisoformat(meta["record_utc"]) - requested
        ).total_seconds()
    return result


def windows(start, end, cadence, batch_size=BATCH_SIZE):
    if end is None:
        yield start, None
        return
    step = timedelta(minutes=batch_size * cadence)
    while start < end:
        yield start, min(end, start + step)
        start += step


def slots(start, end, cadence):
    for i in range(count(start, end, cadence)):
        yield start + timedelta(minutes=i * cadence)


def _committed_paths(db):
    used = set()
    for (inputs,) in db.execute("SELECT inputs FROM observations"):
        for item in json.loads(inputs):
            if item:
                used.add(item[0])
    return used


def register(db, files):
    committed = _committed_paths(db)
    for kind in SERIES:
        for path in files[kind]:
            local = fingerprint(path)
            row = db.execute("SELECT details FROM inventory WHERE path=?", (local[0],)).fetchone()
            if row and (local[0] in committed or json.loads(row[0])[:3] == local):
                continue
            source = describe(path, kind)
            meta = source[4]
            db.execute(
                "INSERT OR REPLACE INTO inventory VALUES(?,?,?,?,?,?)",
                (
                    local[0],
                    kind,
                    meta["record_utc"],
                    meta["time_utc"],
                    meta["HARPNUM"],
                    json.dumps(source, allow_nan=False),
                ),
            )


@dataclass(frozen=True)
class Record:
    requested: datetime
    continuum: list | None
    magnetogram: list | None
    harps: list
    quiet_harp: bool = False

    @property
    def time(self):
        return datetime.fromisoformat(self.continuum[4]["time_utc"]) if self.continuum else None

    @property
    def sources(self):
        return [self.continuum, self.magnetogram, *self.harps]

    @property
    def missing(self):
        if not self.continuum:
            return MISSING[0]
        if not self.magnetogram:
            return MISSING[1]
        if not self.harps and not self.quiet_harp:
            return MISSING[2]
        return None

    @property
    def missing_series(self):
        """Series to re-export; all of them when ``match()`` stopped at continuum."""
        if not self.continuum:
            return tuple(SERIES)
        return tuple(
            name
            for name, value in (
                ("magnetogram", self.magnetogram),
                ("harp", self.harps or self.quiet_harp),
            )
            if not value
        )

    @property
    def flags(self):
        flags = []
        for item in self.sources:
            if item is None:
                continue
            meta = item[4]
            for k in ("QUALITY", "ARM_QUAL"):
                value = meta[k]
                if value is None and k == "ARM_QUAL":
                    continue
                if value not in (0, "0", "0x00000000"):
                    flags.append(
                        f"{meta['segment']} {k}={value if value is not None else 'unknown'}"
                    )
        return flags

    def load(self):
        obs = Observation.from_files(
            self.continuum[0], self.magnetogram[0], (x[0] for x in self.harps)
        )
        if obs.time != self.time:
            raise ValueError("FITS and map timestamps disagree")
        return obs


def _register_quiet_harps(db, data_dir):
    qpath = Path(data_dir) / "harp" / fetch.QUIET_SLOTS_FILENAME
    if not qpath.is_file():
        return
    stamps = json.loads(qpath.read_text(encoding="utf-8"))
    if not stamps:
        return
    db.execute("CREATE TABLE IF NOT EXISTS quiet_harps(nominal TEXT PRIMARY KEY)")
    db.executemany("INSERT OR IGNORE INTO quiet_harps VALUES(?)", ((str(s),) for s in stamps))


def match(db, requested, cadence, tolerance):
    """Choose closest slot with an earlier-time tie break. Never reuse an image."""

    def nearest(kind, centre, seconds, field="nominal"):
        delta = timedelta(seconds=seconds)
        candidates = db.execute(
            f"SELECT {field},details FROM inventory WHERE kind=? "
            f"AND {field} BETWEEN ? AND ? ORDER BY {field},path",
            (kind, (centre - delta).isoformat(), (centre + delta).isoformat()),
        )
        best = None
        for text, details in candidates:
            stamp = datetime.fromisoformat(text)
            delta = abs((stamp - centre).total_seconds())
            if best and delta >= best[0]:
                continue
            if (
                kind != "harp"
                and db.execute(
                    "SELECT 1 FROM used WHERE kind=? AND stamp=?", (kind, text)
                ).fetchone()
            ):
                continue
            best = (delta, text, json.loads(details))
        if best and kind != "harp":
            db.execute("INSERT INTO used VALUES(?,?)", (kind, best[1]))
        return best[2] if best else None

    c = nearest("continuum", requested, min(SLOT_SECONDS, 30 * cadence))
    if c is None:
        return Record(requested, None, None, [])
    exposure = datetime.fromisoformat(c[4]["time_utc"])
    # HMI continuum and field are 45-second products. Restrict pairing to
    # this sampling bin so a gap cannot consume the next minute's field.
    m = nearest("magnetogram", exposure, min(PAIR_SECONDS, cadence * 30), "observed")
    h = nearest("harp", exposure, tolerance)
    patches = {}
    if h:
        for (details,) in db.execute(
            "SELECT details FROM inventory WHERE kind='harp' AND nominal=? ORDER BY harpnum,path",
            (h[4]["record_utc"],),
        ):
            item = json.loads(details)
            patches.setdefault(item[4]["HARPNUM"] or item[0], item)
        return Record(requested, c, m, list(patches.values()))
    quiet = False
    if (
        m is not None
        and db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='quiet_harps'"
        ).fetchone()
    ):
        qdelta = timedelta(seconds=min(float(tolerance), 360.0))
        quiet = (
            db.execute(
                "SELECT 1 FROM quiet_harps WHERE nominal BETWEEN ? AND ? LIMIT 1",
                ((exposure - qdelta).isoformat(), (exposure + qdelta).isoformat()),
            ).fetchone()
            is not None
        )
    return Record(requested, c, m, [], quiet_harp=quiet)


def records(db, start, end, tolerance, *, local, preflight, batch_size=BATCH_SIZE, **options):
    """Persist acquisition independently. Resume only requests the missing slots."""
    cadence = options["cadence"]
    with db:
        db.execute("CREATE TEMP TABLE used(kind TEXT,stamp TEXT,PRIMARY KEY(kind,stamp))")
        db.executemany(
            "INSERT OR IGNORE INTO coverage(slot,status) VALUES(?,'pending')",
            ((s.isoformat(),) for s in slots(start, end, cadence)),
        )
        _register_quiet_harps(db, options["data_dir"])
        # Track removed or modified inputs before deciding whether to reuse.
        for path, kind, details in db.execute("SELECT path,kind,details FROM inventory"):
            if not Path(path).is_file():
                db.execute("DELETE FROM inventory WHERE path=?", (path,))
            elif fingerprint(path) != json.loads(details)[:3]:
                new = describe(path, kind)
                db.execute(
                    "UPDATE inventory SET nominal=?,observed=?,harpnum=?,details=? WHERE path=?",
                    (
                        new[4]["record_utc"],
                        new[4]["time_utc"],
                        new[4]["HARPNUM"],
                        json.dumps(new),
                        path,
                    ),
                )
    if local:
        from .observation import find_local_files

        with db:
            register(db, dict(zip(SERIES, find_local_files(options["data_dir"]), strict=True)))
            _register_quiet_harps(db, options["data_dir"])

    def acquire(left, right, series=None):
        preflight()
        queries = fetch.query_strings(left, right, cadence)
        if series is None or tuple(series) == tuple(SERIES):
            files = fetch._download_files(left, right, **options)
        else:
            files = fetch._download_files(left, right, series=tuple(series), **options)
            queries = {name: queries[name] for name in series}
        with db:
            register(db, files)
            _register_quiet_harps(db, options["data_dir"])
            db.execute(
                "INSERT INTO batches VALUES(?,?)",
                (left.isoformat(), json.dumps(queries)),
            )

    pending = deque()
    for left, right in windows(start, end, cadence, batch_size=batch_size):
        cached = db.execute("SELECT 1 FROM batches WHERE start=?", (left.isoformat(),)).fetchone()
        if not local and not cached:
            acquire(left, right)
        pending.extend((s, bool(cached)) for s in slots(left, right, cadence))
        # Keep boundary slots until the next HARP export is available.
        cutoff = (
            right - timedelta(seconds=tolerance + PAIR_SECONDS + SLOT_SECONDS)
            if right and right != end
            else None
        )
        while pending and (not cutoff or pending[0][0] <= cutoff):
            requested, retry = pending.popleft()
            with db:
                db.execute("SAVEPOINT pairing")
                record = match(db, requested, cadence, tolerance)
                refresh = record.missing and retry and not local
                if refresh:
                    db.execute("ROLLBACK TO pairing")
                db.execute("RELEASE pairing")
            if refresh:
                acquire(requested, None, series=record.missing_series)
                with db:
                    record = match(db, requested, cadence, tolerance)
            yield record
