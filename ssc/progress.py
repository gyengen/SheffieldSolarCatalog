"""One durable SQLite commit per observation. Public tables are recoverable snapshots."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import sqlite3
import uuid
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from . import io
from . import provenance as prov
from .catalog import COLUMNS
from .dictionary import exported_definitions
from .index import index_path, pack_labels
from .records import GOOD, portable

_SCHEMA = """
CREATE TABLE IF NOT EXISTS atmosphere(time TEXT,noaa INTEGER,harpnum INTEGER,payload TEXT,PRIMARY KEY(time,noaa,harpnum));
CREATE TABLE IF NOT EXISTS run(settings TEXT,model TEXT,id TEXT,created TEXT);
CREATE TABLE IF NOT EXISTS batches(start TEXT,queries TEXT);
CREATE INDEX IF NOT EXISTS batch_start ON batches(start);
CREATE TABLE IF NOT EXISTS inventory(path TEXT PRIMARY KEY,kind TEXT,nominal TEXT,
 observed TEXT,harpnum INTEGER,details TEXT);
CREATE INDEX IF NOT EXISTS by_slot ON inventory(kind,nominal);
CREATE INDEX IF NOT EXISTS by_exposure ON inventory(kind,observed);
CREATE TABLE IF NOT EXISTS coverage(slot TEXT PRIMARY KEY,actual TEXT,status TEXT,stage TEXT,
 reason TEXT,flags TEXT,inputs TEXT,stale INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS observations(time TEXT PRIMARY KEY,slot TEXT UNIQUE,inputs TEXT,
 outputs TEXT,alignment TEXT,row_count INTEGER,region_count INTEGER,device TEXT,timings TEXT,segment TEXT,style TEXT);
CREATE TABLE IF NOT EXISTS regions(time TEXT,noaa INTEGER,harpnum INTEGER,roi TEXT,labels BLOB,label_sha256 TEXT,
 PRIMARY KEY(time,harpnum,noaa));
CREATE INDEX IF NOT EXISTS by_noaa ON regions(noaa,time);
CREATE TABLE IF NOT EXISTS segments(id TEXT PRIMARY KEY,started TEXT,finished TEXT,execution TEXT,environment TEXT);
CREATE TABLE IF NOT EXISTS published(name TEXT PRIMARY KEY,info TEXT);
CREATE TABLE IF NOT EXISTS quiet_harps(nominal TEXT PRIMARY KEY);
"""
_NAMES = ",".join(f'"{c}"' for c in COLUMNS)
_OK = "('detections','no_spots','no_numbered_harp')"
_ACTIVE = f"SELECT actual FROM coverage WHERE status IN {_OK} AND stale=0"


@contextmanager
def _atomic_text(path):
    with NamedTemporaryFile(
        mode="w", dir=path.parent, newline="", encoding="utf-8", delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            temporary.replace(path)
        finally:
            stream.close()
            temporary.unlink(missing_ok=True)


def _json_array(stream, items):
    stream.write("[")
    for i, item in enumerate(items):
        if i:
            stream.write(",\n")
        json.dump(item, stream, allow_nan=False)
    stream.write("]")


def _sync_dir(path):
    if os.name == "posix":
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


# Releases whose scientific algorithms, measurements, and SQLite checkpoint
# schema match 0.4.7 (0.4.2 changed JSOC retries only; 0.4.3 added the
# post-run regions_enriched export; 0.4.4 added compatible patch resume;
# 0.4.5 added quiet-Sun confirmation and core audit fixes; 0.4.6 fails fast
# on repeated empty-JSON JSOC poll responses; 0.4.7 uses smaller per-table
# Parquet row groups in release tooling and preserves committed inventory rows
# on resume).
_COMPATIBLE_RESUME_VERSIONS = frozenset({"0.4.1", "0.4.2", "0.4.3", "0.4.4", "0.4.5", "0.4.6"})
_NON_SCIENCE_RESUME_KEYS = frozenset(
    {"style", "export_method", "batch_size", "poll_seconds", "max_wait_polls"}
)


def resume_diff(old, new, *, resume=True):
    """Return (changed_keys, resumed_from) for checkpoint resume checks."""
    changed = sorted(
        k
        for k in old.keys() | new.keys()
        if old.get(k) != new.get(k) and k not in _NON_SCIENCE_RESUME_KEYS
    )
    if (
        resume
        and changed
        and set(changed) <= {"version", "source_sha256"}
        and old.get("version") in _COMPATIBLE_RESUME_VERSIONS
        and old.get("version") != new.get("version")
    ):
        return [], dict(
            version=old.get("version"),
            source_sha256=old.get("source_sha256"),
        )
    return changed, None


class Progress:
    def __init__(self, db, directory, settings):
        self.db, self.directory, self.settings = db, directory, settings
        self.model = {}
        self.processed = self.reused = 0
        self.segment = uuid.uuid4().hex
        self.style = json.dumps(settings.get("style"), sort_keys=True)
        self.resumed_from = None

    def initialize(self, resume):
        import pandas as pd

        db = self.db
        previous = None
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='run'").fetchone():
            previous = db.execute("SELECT settings,model FROM run").fetchone()
        settings = json.dumps(self.settings, sort_keys=True, allow_nan=False)
        if previous:
            old, new = json.loads(previous[0]), json.loads(settings)
            changed, resumed_from = resume_diff(old, new, resume=resume)
            if resumed_from is not None:
                self.resumed_from = resumed_from
            elif changed or not resume:
                raise ValueError(
                    "Cannot resume with different "
                    + ", ".join(changed)
                    + ". Choose another out_dir or resume=False."
                )
            self.model = json.loads(previous[1])
        db.executescript(_SCHEMA)
        segment_meta = dict(
            software_version=self.settings["version"],
            source_sha256=self.settings["source_sha256"],
        )
        if self.resumed_from:
            segment_meta["resumed_from"] = self.resumed_from
        with db:
            io._store_table(db, pd.DataFrame(columns=COLUMNS))
            db.execute("CREATE INDEX IF NOT EXISTS by_time ON spots(time)")
            if not previous:
                db.execute(
                    "INSERT INTO run VALUES(?,'{}',?,?)", (settings, uuid.uuid4().hex, prov.now())
                )
            db.execute(
                "UPDATE segments SET execution='interrupted' WHERE execution IN ('running','publishing')"
            )
            db.execute("UPDATE run SET settings=?", (settings,))
            db.execute(
                "INSERT INTO segments VALUES(?,?,NULL,'running',?)",
                (self.segment, prov.now(), json.dumps(segment_meta)),
            )
        self.run_id, self.created = db.execute("SELECT id,created FROM run").fetchone()

    def cached(self, record):
        row = self.db.execute(
            "SELECT inputs,outputs,row_count,region_count,style FROM observations WHERE slot=? AND time=?",
            (record.requested.isoformat(), str(record.time)),
        ).fetchone()
        if not row or json.loads(row[0]) != record.sources:
            return None
        for table, total in (("spots", row[2]), ("regions", row[3])):
            if (
                self.db.execute(
                    f"SELECT count(*) FROM {table} WHERE time=?", (str(record.time),)
                ).fetchone()[0]
                != total
            ):
                return None
        for payload, digest in self.db.execute(
            "SELECT labels,label_sha256 FROM regions WHERE time=?", (str(record.time),)
        ):
            if hashlib.sha256(payload).hexdigest() != digest:
                return None
        if (
            self.settings.get("extrapolation")
            and self.db.execute(
                "SELECT count(*) FROM atmosphere WHERE time=?", (str(record.time),)
            ).fetchone()[0]
            != row[3]
        ):
            return "render"
        if row[4] != self.style:
            return "render"
        for relative, details in json.loads(row[1]).items():
            path = self.directory / relative
            if not path.is_file() or prov.product(path) != details:
                return "render"
        return "reuse"

    def mark(self, record, status, stage=None, reason=None):
        slot = record.requested.isoformat()
        stale = int(
            status not in GOOD
            and self.db.execute("SELECT 1 FROM observations WHERE slot=?", (slot,)).fetchone()
            is not None
        )
        self.db.execute(
            "UPDATE coverage SET actual=?,status=?,stage=?,reason=?,flags=?,inputs=?,stale=? WHERE slot=?",
            (
                str(record.time) if record.time else None,
                status,
                stage,
                reason,
                json.dumps(record.flags),
                json.dumps([portable(f, record.requested) for f in record.sources]),
                stale,
                slot,
            ),
        )

    def reuse(self, record):
        row = self.db.execute(
            "SELECT row_count,region_count FROM observations WHERE time=?", (str(record.time),)
        ).fetchone()
        with self.db:
            self.mark(
                record, "detections" if row[0] else "no_spots" if row[1] else "no_numbered_harp"
            )
        self.reused += 1

    def install_products(self, staging, products):
        """Move one immutable product tree. A crash can only orphan the new tree."""
        if not products:
            return {}
        base = Path("products") / uuid.uuid4().hex
        outputs = {}
        for path in products:
            if not path.stat().st_size:
                raise OSError("Empty product")
            # Windows requires write access to flush a staged file handle.
            with path.open("r+b" if os.name == "nt" else "rb") as stream:
                os.fsync(stream.fileno())
            outputs[(base / path.relative_to(staging)).as_posix()] = prov.product(path)
        target = self.directory / base
        target.parent.mkdir(exist_ok=True)
        for folder, _, _ in os.walk(staging, topdown=False):
            _sync_dir(folder)
        staging.replace(target)
        _sync_dir(target.parent)
        return outputs

    def commit(self, record, catalog, model, staging, products, timings, render=False):
        stamp, slot = str(record.time), record.requested.isoformat()
        info = dict(model or {})
        alignment = info.pop("alignment", None)
        if (
            info
            and self.model
            and info.get("checkpoint_sha256") != self.model.get("checkpoint_sha256")
        ):
            raise ValueError("U-Net checkpoint changed during the run")
        outputs = self.install_products(staging, products)
        with self.db:
            db = self.db
            db.execute("BEGIN IMMEDIATE")
            if self.settings.get("extrapolation"):
                db.execute(
                    "DELETE FROM atmosphere WHERE time=? OR time IN (SELECT time FROM observations WHERE slot=?)",
                    (stamp, slot),
                )
                db.executemany(
                    "INSERT INTO atmosphere VALUES(?,?,?,?)",
                    ((stamp, *item) for item in catalog.magnetic_records),
                )
            if render:
                db.execute(
                    "UPDATE observations SET outputs=?,style=? WHERE time=?",
                    (json.dumps(outputs), self.style, stamp),
                )
            else:
                df = catalog.measure()
                for table in ("spots", "regions"):
                    db.execute(
                        f"DELETE FROM {table} WHERE time IN (SELECT time FROM observations WHERE slot=?)",
                        (slot,),
                    )
                db.execute("DELETE FROM observations WHERE slot=?", (slot,))
                for g in catalog:
                    labels = pack_labels(g)
                    db.execute(
                        "INSERT INTO regions VALUES(?,?,?,?,?,?)",
                        (
                            stamp,
                            g.noaa,
                            g.harpnum,
                            json.dumps(g.roi),
                            labels,
                            hashlib.sha256(labels).hexdigest(),
                        ),
                    )
                io._store_table(db, df)
                if info:
                    db.execute("UPDATE run SET model=?", (json.dumps(info),))
                db.execute(
                    "INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        stamp,
                        slot,
                        json.dumps(record.sources),
                        json.dumps(outputs),
                        json.dumps(alignment) if alignment else None,
                        len(df),
                        len(catalog),
                        info.get("device"),
                        json.dumps(timings),
                        self.segment,
                        self.style,
                    ),
                )
            row = db.execute(
                "SELECT row_count,region_count FROM observations WHERE slot=?", (slot,)
            ).fetchone()
            self.mark(
                record, "detections" if row[0] else "no_spots" if row[1] else "no_numbered_harp"
            )
        if info:
            self.model = info
        self.processed += 1

    def _snapshot(self, fmt):
        """Stream from committed rows only. Never append to a previous export."""
        output = self.directory / f"catalog.{fmt}"
        from .analysis import (
            REGION_ENRICHED,
            aggregate_enriched,
            project_regions,
            region_fields,
            region_rows,
            save_regions,
            table_columns,
        )

        fields = table_columns(self.settings["columns"], fmt == "sqlite")
        regional = region_fields(self.settings["columns"])

        def summaries():
            return region_rows(self.db, f" WHERE time IN ({_ACTIVE})", ())

        def enriched_summaries():
            return region_rows(
                self.db, f" WHERE time IN ({_ACTIVE})", (), aggregator=aggregate_enriched
            )

        names = ",".join(f'"{name}"' for name in fields)
        query = f"SELECT {names} FROM spots WHERE time IN ({_ACTIVE}) ORDER BY time,rowid"
        if fmt == "parquet":
            from .parquet import write

            write(output, fields, self.db.execute(query))
            if self.settings["include_regions"]:
                write(
                    self.directory / "regions.parquet",
                    regional,
                    project_regions(summaries(), regional),
                )
                write(
                    self.directory / "regions_enriched.parquet",
                    REGION_ENRICHED,
                    enriched_summaries(),
                )
        elif fmt == "csv":
            with _atomic_text(output) as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(fields)
                writer.writerows(self.db.execute(query))
            if self.settings["include_regions"]:
                with _atomic_text(self.directory / "regions.csv") as stream:
                    writer = csv.writer(stream, lineterminator="\n")
                    writer.writerow(regional)
                    writer.writerows(project_regions(summaries(), regional))
                with _atomic_text(self.directory / "regions_enriched.csv") as stream:
                    writer = csv.writer(stream, lineterminator="\n")
                    writer.writerow(REGION_ENRICHED)
                    writer.writerows(enriched_summaries())
        else:
            import pandas as pd

            with TemporaryDirectory(dir=self.directory / ".ssc") as temp:
                path = Path(temp) / "catalog.sqlite"
                with closing(sqlite3.connect(path)) as db, db:
                    io._store_table(db, pd.DataFrame(columns=fields))
                    db.executemany(
                        f"INSERT INTO spots VALUES({','.join('?' for _ in fields)})",
                        self.db.execute(query),
                    )
                    db.executescript("""
                        CREATE INDEX by_noaa ON spots(noaa,time);
                        CREATE VIEW features AS SELECT * FROM spots WHERE obs_type='continuum';
                        CREATE TABLE coverage(slot TEXT PRIMARY KEY,actual TEXT,status TEXT,stage TEXT,reason TEXT,flags TEXT,stale INTEGER);
                        CREATE TABLE metadata(run_id TEXT,schema_version TEXT,software_version TEXT,
                            area_method TEXT,comparison_area_method TEXT,solar_radius_km REAL,
                            umbra_method TEXT, magnetic_status TEXT, potential_field_status TEXT);
                    """)
                    db.execute(
                        "INSERT INTO metadata VALUES(?,?,?,?,?,?,?,?,?)",
                        (
                            self.run_id,
                            prov.SCHEMA,
                            self.settings["version"],
                            prov.AREA_METHOD,
                            prov.COMPARISON_AREA_METHOD,
                            prov.SOLAR_RADIUS_KM,
                            prov.method()["umbra"]["method"],
                            prov.measurement_status()["magnetic"],
                            prov.measurement_status()["potential_field"],
                        ),
                    )
                    db.executemany(
                        "INSERT INTO coverage VALUES(?,?,?,?,?,?,?)",
                        self.db.execute(
                            "SELECT slot,actual,status,stage,reason,flags,stale FROM coverage ORDER BY slot"
                        ),
                    )
                    if self.settings["include_regions"]:
                        save_regions(db, summaries(), regional)
                        save_regions(
                            db,
                            enriched_summaries(),
                            REGION_ENRICHED,
                            table="regions_enriched",
                        )
                    if self.settings.get("extrapolation"):
                        self.publish_model((), db)
                path.replace(output)
        return prov.product(output)

    def _observations(self):
        rows = self.db.execute("""SELECT c.slot,c.actual,c.status,c.stage,c.reason,c.flags,c.inputs,c.stale,
          o.outputs,o.row_count,o.region_count,o.device,o.timings,o.segment,o.alignment,o.style
          FROM coverage c LEFT JOIN observations o ON c.slot=o.slot ORDER BY c.slot""")
        for (
            slot,
            t,
            status,
            stage,
            error,
            flags,
            inputs,
            stale,
            files,
            n,
            r,
            device,
            timings,
            segment,
            align,
            style,
        ) in rows:
            yield dict(
                requested_utc=slot,
                time_utc=t,
                status=status,
                stage=stage,
                error=error,
                stale=bool(stale),
                flags=json.loads(flags or "[]"),
                inputs=json.loads(inputs or "[]"),
                measurements=0 if stale else n or 0,
                regions=0 if stale else r or 0,
                outputs={} if stale else json.loads(files or "{}"),
                device=device,
                seconds=json.loads(timings or "{}"),
                segment=segment,
                alignment=json.loads(align or "null"),
                style=json.loads(style or "null"),
            )

    def publish_model(self, formats, connection=None):
        from .atmosphere import publish, records
        from .potential import PotentialField

        return publish(
            self.directory,
            formats,
            PotentialField(**self.settings["extrapolation"]),
            lambda t: records(self.db, f" WHERE time IN ({_ACTIVE})", (), t),
            connection,
        )

    def finish(self, exhausted):
        db = self.db
        execution = "finished" if exhausted else "interrupted"
        env = prov.environment()
        env["software_version"] = self.settings["version"]
        env["source_sha256"] = self.settings["source_sha256"]
        if self.resumed_from:
            env["resumed_from"] = self.resumed_from
        with db:
            db.execute(
                "UPDATE segments SET finished=?,execution=?,environment=? WHERE id=?",
                (
                    prov.now(),
                    "publishing" if exhausted else execution,
                    json.dumps(env),
                    self.segment,
                ),
            )
        counts = dict(db.execute("SELECT status,count(*) FROM coverage GROUP BY status"))
        gaps = sum(n for key, n in counts.items() if key not in GOOD)
        status = ("partial" if gaps else "complete") if exhausted else "interrupted"
        exported = {
            f"catalog.{fmt}": self._snapshot(fmt)
            for fmt in self.settings["formats"]
            if fmt in io.TABLE_FORMATS
        }
        if self.settings["include_regions"] and "parquet" in self.settings["formats"]:
            exported["regions.parquet"] = prov.product(self.directory / "regions.parquet")
            exported["regions_enriched.parquet"] = prov.product(
                self.directory / "regions_enriched.parquet"
            )
        if self.settings["include_regions"] and "csv" in self.settings["formats"]:
            exported["regions.csv"] = prov.product(self.directory / "regions.csv")
            exported["regions_enriched.csv"] = prov.product(self.directory / "regions_enriched.csv")
        if self.settings.get("extrapolation"):
            for path in self.publish_model(set(self.settings["formats"]) - {"sqlite"}):
                exported[path.name] = prov.product(path)
        if exhausted and "html" in self.settings["formats"]:
            from .index import CatalogIndex

            path = CatalogIndex(self.directory).report(
                self.directory / "report.html", columns=self.settings["columns"]
            )
            exported[path.name] = prov.product(path)
        public = {k: v for k, v in self.settings.items() if k != "data_dir"}
        # Sum one observation channel only. Stale and failed retries are excluded.
        whole, unsplit, cores = db.execute(
            f"""SELECT count(*) FILTER (WHERE feature='whole_spot'),
                       count(*) FILTER (WHERE feature='whole_spot'
                           AND instr('|'||quality_flags||'|','|unsplit|')>0),
                       count(*) FILTER (WHERE feature='umbra')
                  FROM spots WHERE obs_type='continuum' AND time IN ({_ACTIVE})"""
        ).fetchone()
        summary = dict(
            software="Sheffield Solar Catalog",
            software_version=self.settings["version"],
            schema_version=prov.SCHEMA,
            run_id=self.run_id,
            created_utc=self.created,
            updated_utc=prov.now(),
            settings=public,
            field_definitions=exported_definitions(
                public["columns"],
                public["include_regions"],
                public["formats"],
                public.get("extrapolation"),
            ),
            detections=dict(whole_spots=whole, unsplit=unsplit, umbrae=cores),
            method=prov.method(),
            model=self.model,
            status=status,
            execution=execution,
            coverage=counts,
            processed=self.processed,
            reused=self.reused,
            failed=counts.get("failed", 0),
            gaps=gaps,
            files=exported,
        )
        from .publication import publish

        publish(self.directory, summary)
        manifest = self.directory / "catalog_metadata.json"
        with _atomic_text(manifest) as stream:
            stream.write(json.dumps(summary, indent=2, allow_nan=False)[:-1])
            arrays = {
                "segments": (
                    dict(
                        id=i,
                        started_utc=s,
                        finished_utc=f,
                        execution=execution if i == self.segment else x,
                        environment=json.loads(env or "{}"),
                    )
                    for i, s, f, x, env in db.execute("SELECT * FROM segments ORDER BY rowid")
                ),
                "queries": (
                    json.loads(q)
                    for (q,) in db.execute("SELECT queries FROM batches ORDER BY rowid")
                ),
                "inventory": (
                    portable(json.loads(src))
                    for (src,) in db.execute(
                        "SELECT details FROM inventory ORDER BY nominal,kind,harpnum"
                    )
                ),
                "observations": self._observations(),
            }
            for name, items in arrays.items():
                stream.write(', "' + name + '": ')
                _json_array(stream, items)
            stream.write("}\n")
        exported[manifest.name] = prov.product(manifest)
        with db:
            db.execute("UPDATE segments SET execution=? WHERE id=?", (execution, self.segment))
            db.executemany(
                "INSERT OR REPLACE INTO published VALUES(?,?)",
                ((k, json.dumps(v)) for k, v in exported.items()),
            )
        _sync_dir(self.directory)
        return gaps


@contextmanager
def writer(directory):
    path = index_path(directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path.parent / "writer.sqlite", timeout=0)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as exc:
            raise RuntimeError(f"cannot lock {directory} for writing") from exc
        with closing(sqlite3.connect(path)) as db:
            yield db


@contextmanager
def session(directory, settings, resume):
    with writer(directory) as db:
        progress = Progress(db, directory, settings)
        progress.initialize(resume)
        yield progress
