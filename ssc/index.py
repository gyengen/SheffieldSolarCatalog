"""Read a streamed catalogue without loading the original observing run."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Mapping
from contextlib import closing
from datetime import datetime
from io import BytesIO
from pathlib import Path

import numpy as np

from .analysis import (
    REGION_ENRICHED,
    Analysis,
    aggregate_enriched,
    project_regions,
    region_fields,
    save_regions,
    table_columns,
)
from .catalog import Catalog, SunspotGroup
from .configuration import preferences
from .detect import components, umbra_parent_ids
from .fetch import to_datetime
from .records import fingerprint


def index_path(directory):
    return Path(directory) / ".ssc" / "index.sqlite"


def pack_labels(group):
    """Losslessly retain the measured pixels, including holes, without maps."""
    with BytesIO() as buffer:
        extra = (
            {}
            if group.unsplit_ids is None
            else {"unsplit_ids": np.asarray(group.unsplit_ids, dtype=np.int32)}
        )
        np.savez_compressed(buffer, overlap=group.overlap, **extra, **group.pixel_ids)
        return buffer.getvalue()


class _Images(Mapping):
    """Share one prepared pair between the selected regions of a timestamp."""

    def __init__(self, inputs):
        self.inputs = inputs[:2]
        self._pair = {}

    def __iter__(self):
        return iter(("continuum", "magnetogram"))

    def __len__(self):
        return 2

    def __getitem__(self, key):
        if key not in ("continuum", "magnetogram"):
            raise KeyError(key)
        if key not in self._pair:
            import sunpy.map

            from .preprocess import prepare_map

            source = self.inputs[int(key == "magnetogram")]
            if fingerprint(source[0]) != source[:3]:
                raise ValueError("Raw image changed. Verify inputs or relink by digest.")
            self._pair[key] = prepare_map(sunpy.map.Map(source[0]), key)
        return self._pair[key]


def _unpack(row, images):
    stamp, noaa, roi, payload, _, harpnum = row
    with np.load(BytesIO(payload), allow_pickle=False) as archive:
        overlap = bool(archive["overlap"]) if "overlap" in archive else False
        unsplit = tuple(map(int, archive["unsplit_ids"])) if "unsplit_ids" in archive else None
        ids = {name: archive[name] for name in ("penumbra", "umbra")}
    outer, cores = ids["penumbra"], ids["umbra"]
    return SunspotGroup(
        noaa=noaa,
        harpnum=harpnum,
        time=datetime.fromisoformat(stamp),
        roi=tuple(map(tuple, json.loads(roi))),
        images=images,
        penumbra=components(outer > 0)[0],
        umbra=components(cores > 0)[0],
        penumbra_mask=outer > 0,
        umbra_mask=cores > 0,
        pixel_ids=ids,
        overlap=overlap,
        unsplit_ids=unsplit,
        umbra_parent_ids=umbra_parent_ids(cores, outer),
    )


class CatalogIndex(Analysis):
    """Read-only selection of saved regions. No connection stays open at rest.

    Indexing reads compressed labels. Accessing group.images or plotting
    lazily prepares the original FITS pair without invoking the network.
    """

    def __init__(self, out_dir, *, noaa=None, time=None):
        self.out_dir = Path(out_dir).expanduser().resolve()
        self._path = index_path(self.out_dir)
        if not self._path.is_file():
            raise FileNotFoundError(f"no SSC streaming index in {self.out_dir}")
        with self._connect() as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='coverage'").fetchone():
                raise ValueError(
                    "Legacy or empty catalogue. Read it with its original SSC version and start a new run in a separate directory."
                )
            columns = {c[1] for c in db.execute("PRAGMA table_info(spots)")}
            self._legacy_area = "area_method" not in columns
        self._noaa = noaa
        self._time = time

    def _connect(self):
        return closing(sqlite3.connect(self._path.as_uri() + "?mode=ro", uri=True))

    def _where(self, include_stale=False):
        filters = {}
        if self._noaa is not None:
            filters["noaa"] = int(self._noaa)
        if self._time is not None:
            filters["time"] = self._time.isoformat(sep=" ")
        where = " AND ".join(f"{key}=?" for key in filters)
        if not include_stale:
            from .progress import _ACTIVE

            where = (where + " AND " if where else "") + f"time IN ({_ACTIVE})"
        return (" WHERE " + where if where else ""), tuple(filters.values())

    def _values(self, expression, order=""):
        where, args = self._where()
        with self._connect() as db:
            return [
                r[0] for r in db.execute(f"SELECT {expression} FROM regions{where} {order}", args)
            ]

    def __len__(self):
        return self._values("COUNT(*)")[0]

    def __repr__(self):
        return f"CatalogIndex({len(self)} groups, out_dir={str(self.out_dir)!r})"

    @property
    def times(self):
        """Sorted list of distinct observation timestamps (UTC) in this selection."""
        return [datetime.fromisoformat(t) for t in self._values("DISTINCT time", "ORDER BY time")]

    @property
    def noaa_numbers(self):
        """Sorted list of distinct NOAA active-region numbers in this selection."""
        return self._values("DISTINCT noaa", "ORDER BY noaa")

    @property
    def failures(self):
        """Run-wide unsuccessful observations, including missing input pairs."""
        with self._connect() as db:
            return {
                datetime.fromisoformat(t): error or status
                for t, error, status in db.execute(
                    "SELECT slot,reason,status FROM coverage WHERE status NOT IN ('detections','no_spots','no_numbered_harp') ORDER BY slot"
                )
            }

    def atmospheric_table(self, table="potential_field", *, limit=None):
        """Read saved model rows for this selection without opening any FITS."""
        from itertools import islice

        import pandas as pd

        from .atmosphere import TABLES, fields, records
        from .potential import PotentialField

        if table not in TABLES:
            raise ValueError(f"Choose from {TABLES}")
        with self._connect() as db:
            cfg = json.loads(db.execute("SELECT settings FROM run").fetchone()[0]).get(
                "extrapolation"
            )
            if not cfg:
                raise ValueError("No stored model. Use catalog.extrapolate() with the raw images.")
            return pd.DataFrame(
                islice(records(db, *self._where(), table), limit),
                columns=fields(table, PotentialField(**cfg)),
            )

    def parameters(self):
        """Run-wide public settings, with private locations and credentials omitted."""
        with self._connect() as db:
            cfg = json.loads(db.execute("SELECT settings FROM run").fetchone()[0])
        cfg.pop("data_dir", None)
        return cfg

    def describe(self, name=None):
        """Return the definition for one field name or all available fields."""
        from .dictionary import describe

        return describe(name)

    def cite(self, format="text"):
        """Return the software citation (`"text"` or `"bibtex"`) for the version that created this catalogue."""
        from .publication import cite

        return cite(format, version=self.parameters()["version"])

    def methods(self):
        """Return the archived run-wide methods draft, even for a selection."""
        path = self.out_dir / "METHODS.md"
        if not path.is_file():
            raise ValueError("This archive has no methods draft")
        return path.read_text(encoding="utf-8").split("\n\n", 1)[-1].strip()

    def save_config(self, path):
        """Write a portable copy of this run's `run_config.json` to `path`."""
        from .publication import save_json

        return save_json(
            path, json.loads((self.out_dir / "run_config.json").read_text(encoding="utf-8"))
        )

    def iter_files(self):
        """Yield public products from the whole run without loading all paths."""
        with self._connect() as db:
            settings = json.loads(db.execute("SELECT settings FROM run").fetchone()[0])
            if settings.get("extrapolation"):
                from .atmosphere import TABLES

                for t in TABLES:
                    for ext in ("csv", "parquet"):
                        if ext in settings["formats"]:
                            yield self.out_dir / f"{t}.{ext}"
            for (name,) in db.execute(
                "SELECT name FROM published WHERE name IN ('METHODS.md','CITATION.bib','run_config.json') ORDER BY name"
            ):
                yield self.out_dir / name
            summary = self.out_dir / "catalog_metadata.json"
            if summary.is_file():
                yield summary
            if settings.get("include_regions") and "csv" in settings["formats"]:
                yield self.out_dir / "regions.csv"
                enriched_csv = self.out_dir / "regions_enriched.csv"
                if enriched_csv.is_file():
                    yield enriched_csv
            if "html" in settings["formats"]:
                yield self.out_dir / "report.html"
            if settings.get("include_regions") and "parquet" in settings["formats"]:
                yield self.out_dir / "regions.parquet"
                enriched_parquet = self.out_dir / "regions_enriched.parquet"
                if enriched_parquet.is_file():
                    yield enriched_parquet
            for fmt in ("sqlite", "csv", "parquet"):
                if fmt in settings["formats"]:
                    yield self.out_dir / f"catalog.{fmt}"
            for (files,) in db.execute(
                "SELECT outputs FROM observations JOIN coverage USING(slot) WHERE stale=0 ORDER BY time"
            ):
                for name in json.loads(files):
                    yield self.out_dir / name

    @property
    def files(self):
        """List of run-wide products. Use iter_files for large archives."""
        return list(self.iter_files())

    @property
    def model_info(self):
        """Return the recorded segmentation model metadata and checkpoint digest."""
        with self._connect() as db:
            return json.loads(db.execute("SELECT model FROM run").fetchone()[0])

    def select(self, noaa=None, time=None):
        """Restrict the index before accessing images or reading measurements."""
        return CatalogIndex(
            self.out_dir,
            noaa=self._noaa if noaa is None else int(noaa),
            time=self._time if time is None else to_datetime(time),
        )

    def _groups(self, offset=None, limit=1, include_stale=False):
        where, args = self._where(include_stale)
        query = (
            "SELECT time,noaa,roi,labels,inputs,harpnum FROM regions "
            "JOIN observations USING(time)" + where + " ORDER BY time,noaa,harpnum"
        )
        if offset is not None:
            query += " LIMIT ? OFFSET ?"
            args += (limit, offset)
        previous = None
        with self._connect() as db:
            for row in db.execute(query, args):
                if row[0] != previous:
                    images = _Images(json.loads(row[4]))
                    previous = row[0]
                yield _unpack(row, images)

    def __iter__(self):
        return self._groups()

    def __getitem__(self, index):
        from operator import index as as_index

        if isinstance(index, slice):
            start, stop, step = index.indices(len(self))
            if step == 1:
                return list(self._groups(start, max(0, stop - start)))
            return [self[i] for i in range(start, stop, step)]
        index = as_index(index)
        if index < 0:
            index += len(self)
        if index >= 0:
            with closing(self._groups(index)) as rows:
                group = next(rows, None)
                if group is not None:
                    return group
        raise IndexError("catalogue index out of range")

    def _query(self):
        where, args = self._where()
        # Keep old numerical values identifiable when inspecting a dev4 run.
        columns = "*, 'gradient_product_v1' AS area_method" if self._legacy_area else "*"
        return f"SELECT {columns} FROM spots" + where + " ORDER BY time,rowid", args

    def iter_measurements(self, chunksize=10000):
        """Yield DataFrame chunks directly from disk, without reading images."""
        import pandas as pd

        if chunksize < 1:
            raise ValueError("chunksize must be positive")
        sql, args = self._query()
        with self._connect() as db:
            yield from pd.read_sql_query(
                sql,
                db,
                params=args,
                chunksize=chunksize,
                parse_dates={"time": {"format": "ISO8601"}},
            )

    def measure(self):
        """Load the selection's entire measurement table into memory on request."""
        import pandas as pd

        sql, args = self._query()
        with self._connect() as db:
            return pd.read_sql_query(
                sql, db, params=args, parse_dates={"time": {"format": "ISO8601"}}
            )

    to_dataframe = measure

    def coverage(self):
        """One row per requested slot, including gaps and valid empty observations."""
        import pandas as pd

        with self._connect() as db:
            return pd.read_sql_query(
                """SELECT c.slot AS requested_utc,c.actual AS time_utc,
              c.status,c.stage,c.reason,c.flags,c.stale,
              CASE WHEN c.stale=0 THEN coalesce(o.region_count,0) ELSE 0 END AS regions,
              CASE WHEN c.stale=0 THEN coalesce(o.row_count,0) ELSE 0 END AS measurements,
              o.device FROM coverage c LEFT JOIN observations o USING(slot) ORDER BY c.slot""",
                db,
            )

    def failure_table(self):
        """Return a DataFrame of non-succeeded slots with suggested recovery actions and candidate NOAA/HARP pairs."""
        from .records import GOOD

        df = self.coverage()
        failed = df.loc[~df.status.isin(GOOD)].copy()
        failed["action"] = failed.status.map(
            {
                "missing_continuum": "Restore continuum or resume acquisition",
                "missing_magnetogram": "Restore magnetogram or resume acquisition",
                "missing_harp": "Restore HARP files or resume acquisition",
                "rejected_quality": "Inspect raw quality flags",
                "pending": "Resume interrupted run",
                "failed": "Check the recorded stage and logs, then resume",
            }
        )
        from collections import defaultdict

        from .observation import _resolve_noaa

        refs = defaultdict(list)
        with self._connect() as db:
            for slot, inputs in db.execute(
                "SELECT slot,inputs FROM coverage WHERE status NOT IN ('detections','no_spots','no_numbered_harp')"
            ):
                for info in json.loads(inputs or "[]"):
                    if info and info["segment"] == "bitmap":
                        noaa_val, _ = _resolve_noaa(info.get("NOAA_AR"), info.get("NOAA_ARS"))
                        refs[slot].append((noaa_val, info["HARPNUM"]))
        failed["noaa_harp_candidates"] = [refs[s] for s in failed.requested_utc]
        return failed

    def summary(self):
        """Coverage is run-wide. Counts refer to this selection's verified commits."""
        from .records import GOOD

        where, args = self._where()
        with self._connect() as db:
            run_id, settings = db.execute("SELECT id,settings FROM run").fetchone()
            counts = dict(db.execute("SELECT status,count(*) FROM coverage GROUP BY status"))
            features = dict(
                db.execute(
                    "SELECT feature,count(*) FROM spots"
                    + where
                    + " AND obs_type='continuum' GROUP BY feature",
                    args,
                )
            )
            n = db.execute("SELECT count(*) FROM spots" + where, args).fetchone()[0]
            state = db.execute(
                "SELECT execution FROM segments ORDER BY rowid DESC LIMIT 1"
            ).fetchone()[0]
        return dict(
            run_id=run_id,
            source=json.loads(settings)["source"],
            execution=state,
            slots=sum(counts.values()),
            coverage=counts,
            gaps=sum(v for k, v in counts.items() if k not in GOOD),
            regions=len(self),
            whole_spots=features.get("whole_spot", 0),
            umbrae=features.get("umbra", 0),
            measurements=n,
        )

    def verify(self, *, raw=True):
        """Rehash products and optionally inputs. Report completeness separately."""
        from .provenance import product

        errors = []
        checked = 0

        def check(path, expected):
            nonlocal checked
            checked += 1
            if not path.is_file() or product(path) != expected:
                errors.append(f"Missing or changed file {path.name}")

        with self._connect() as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                errors.append("Damaged index")
            for stamp, labels, checksum in db.execute(
                "SELECT time,labels,label_sha256 FROM regions"
            ):
                if hashlib.sha256(labels).hexdigest() != checksum:
                    errors.append(f"Changed pixel labels for {stamp}")
            for name, info in db.execute("SELECT name,info FROM published"):
                check(self.out_dir / name, json.loads(info))
            for stamp, outputs, n, r in db.execute(
                "SELECT time,outputs,row_count,region_count FROM observations"
            ):
                for name, info in json.loads(outputs).items():
                    check(self.out_dir / name, info)
                for table, size in (("spots", n), ("regions", r)):
                    if (
                        db.execute(
                            f"SELECT COUNT(*) FROM {table} WHERE time=?", (stamp,)
                        ).fetchone()[0]
                        != size
                    ):
                        errors.append(f"Incorrect {table} count for {stamp}")
            if raw:
                for (details,) in db.execute("SELECT details FROM inventory"):
                    path, size, _, sha, _ = json.loads(details)
                    check(Path(path), dict(bytes=size, sha256=sha))
            settings = json.loads(db.execute("SELECT settings FROM run").fetchone()[0])
            for stamp, inputs in db.execute("SELECT time,inputs FROM observations"):
                for f in json.loads(inputs):
                    if (
                        f
                        and raw
                        and not db.execute(
                            "SELECT 1 FROM inventory WHERE path=? AND details=?",
                            (f[0], json.dumps(f)),
                        ).fetchone()
                    ):
                        errors.append(f"Changed original for {stamp}")
            if db.execute("SELECT count(*) FROM published").fetchone()[0] < 1 + len(
                set(settings["formats"]) & {"csv", "sqlite", "parquet", "html"}
            ):
                errors.append("Missing export inventory")
        summary = self.summary()
        if summary["execution"] != "finished":
            errors.append("Incomplete execution. Resume to rebuild public exports.")
        return dict(ok=not errors, checked=checked, errors=errors, gaps=summary["gaps"])

    def export(
        self,
        out_dir,
        formats=("csv", "sqlite"),
        *,
        style=None,
        full_disk=False,
        columns="basic",
        include_regions=True,
    ):
        """Export a selection one timestamp at a time. Include run-wide coverage."""
        import csv

        from . import io
        from .params import PlotStyle
        from .planning import validate_style
        from .progress import _json_array
        from .provenance import AREA_METHOD, product

        if type(include_regions) is not bool:
            raise TypeError("include_regions must be boolean")
        fields = table_columns(columns)
        target = Path(out_dir).expanduser().resolve()
        formats = io.normalize_formats(formats)
        if style is not None:
            validate_style(style)
        if target.exists() and any(target.iterdir()):
            raise FileExistsError("Use an empty export directory")
        target.mkdir(parents=True, exist_ok=True)
        if "parquet" in formats:
            from .parquet import write

            write(
                target / "catalog.parquet",
                fields,
                (
                    r
                    for chunk in self.iter_measurements()
                    for r in chunk.reindex(columns=fields).itertuples(index=False, name=None)
                ),
            )
            if include_regions:
                regional = region_fields(columns)
                write(
                    target / "regions.parquet",
                    regional,
                    project_regions(self._region_rows(), regional),
                )
                write(
                    target / "regions_enriched.parquet",
                    REGION_ENRICHED,
                    self._region_rows(aggregator=aggregate_enriched),
                )
        for i, chunk in enumerate(
            self.iter_measurements() if set(formats) & {"csv", "sqlite"} else []
        ):
            if "csv" in formats:
                chunk.reindex(columns=fields).to_csv(
                    target / "catalog.csv", index=False, mode="a", header=i == 0
                )
            if "sqlite" in formats:
                io.write_sqlite(
                    chunk.reindex(columns=table_columns(columns, True)), target / "catalog.sqlite"
                )
        if include_regions:
            regional = region_fields(columns)
            if "csv" in formats:
                with (target / "regions.csv").open("w", newline="", encoding="utf-8") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(regional)
                    writer.writerows(project_regions(self._region_rows(), regional))
                with (target / "regions_enriched.csv").open(
                    "w", newline="", encoding="utf-8"
                ) as stream:
                    writer = csv.writer(stream)
                    writer.writerow(REGION_ENRICHED)
                    writer.writerows(self._region_rows(aggregator=aggregate_enriched))
            if "sqlite" in formats:
                with closing(sqlite3.connect(target / "catalog.sqlite")) as conn, conn:
                    save_regions(conn, self._region_rows(), regional)
                    save_regions(
                        conn,
                        self._region_rows(aggregator=aggregate_enriched),
                        REGION_ENRICHED,
                        table="regions_enriched",
                    )
        with self._connect() as db:
            cfg = json.loads(db.execute("SELECT settings FROM run").fetchone()[0]).get(
                "extrapolation"
            )
            if cfg:
                from .atmosphere import publish, records
                from .potential import PotentialField

                publish(
                    target,
                    formats,
                    PotentialField(**cfg),
                    lambda name: records(db, *self._where(), name),
                )
        if "html" in formats:
            self.report(target / "report.html", columns=columns)
        with (
            self._connect() as db,
            (target / "coverage.csv").open("w", newline="", encoding="utf-8") as out,
        ):
            cursor = db.execute(
                "SELECT slot,actual,status,stage,reason,flags,stale FROM coverage ORDER BY slot"
            )
            writer = csv.writer(out)
            writer.writerow([x[0] for x in cursor.description])
            writer.writerows(cursor)
        if set(formats) - io.TABLE_FORMATS - {"html"}:
            for stamp in self.times:
                io.write_products(
                    Catalog(self.select(time=stamp), strict=True),
                    target,
                    formats,
                    style or PlotStyle(),
                    full_disk,
                )
        from .dictionary import exported_definitions

        manifest = target / "selection.json"
        with manifest.open("w", encoding="utf-8") as stream:
            header = dict(
                columns=columns,
                include_regions=include_regions,
                extrapolation=cfg,
                parent_run=self.summary()["run_id"],
                field_definitions=exported_definitions(columns, include_regions, formats, cfg),
                magnetic_status="experimental",
                potential_field_status="experimental",
                area_method="gradient_product_v1" if self._legacy_area else AREA_METHOD,
                noaa=self._noaa,
                time=self._time.isoformat() if self._time else None,
                coverage="run-wide",
            )
            stream.write(json.dumps(header)[:-1] + ', "files": ')
            _json_array(
                stream,
                (
                    {"path": p.relative_to(target).as_posix(), **product(p)}
                    for p in target.rglob("*")
                    if p.is_file() and p != manifest
                ),
            )
            stream.write("}\n")
        return target

    def relink(self, data_dir):
        """Relocate raw inputs by SHA-256, committing only after all files match."""
        from .progress import writer
        from .provenance import digest

        root = Path(data_dir).expanduser().resolve()
        if not root.is_dir():
            raise FileNotFoundError(root)
        with writer(self.out_dir) as db, db:
            db.execute("CREATE TEMP TABLE paths(hash TEXT PRIMARY KEY,path TEXT)")
            for path in root.rglob("*.fits"):
                db.execute("INSERT OR IGNORE INTO paths VALUES(?,?)", (digest(path), str(path)))

            def updated(source):
                if source is None:
                    return None
                match = db.execute("SELECT path FROM paths WHERE hash=?", (source[3],)).fetchone()
                if match is None:
                    raise ValueError(f"No digest match for {Path(source[0]).name}")
                return fingerprint(match[0]) + source[3:]

            db.execute("CREATE TEMP TABLE moved AS SELECT * FROM inventory WHERE 0")
            for _, kind, nominal, observed, harpnum, details in db.execute(
                "SELECT * FROM inventory"
            ):
                src = updated(json.loads(details))
                db.execute(
                    "INSERT INTO moved VALUES(?,?,?,?,?,?)",
                    (src[0], kind, nominal, observed, harpnum, json.dumps(src)),
                )
            db.execute("DELETE FROM inventory")
            db.execute("INSERT OR IGNORE INTO inventory SELECT * FROM moved")
            for stamp, inputs in db.execute("SELECT time,inputs FROM observations"):
                db.execute(
                    "UPDATE observations SET inputs=? WHERE time=?",
                    (json.dumps([updated(f) for f in json.loads(inputs)]), stamp),
                )
            cfg = json.loads(db.execute("SELECT settings FROM run").fetchone()[0])
            cfg["data_dir"] = str(root)
            db.execute("UPDATE run SET settings=?", (json.dumps(cfg),))
        return self

    def cleanup(self, *, dry_run=True):
        """List orphan product attempts. Deletion requires explicit dry_run=False."""
        import shutil

        from .progress import writer

        with writer(self.out_dir) as db:
            keep = {
                Path(name).parts[1]
                for (files,) in db.execute("SELECT outputs FROM observations")
                for name in json.loads(files)
            }
            paths = [
                p
                for p in (self.out_dir / "products").glob("*")
                if p.name not in keep
                and p.is_dir()
                and not p.is_symlink()
                and len(p.name) == 32
                and all(c in "0123456789abcdef" for c in p.name)
            ]
            if dry_run is False:
                for path in paths:
                    shutil.rmtree(path)
        return paths

    def plot_full_disk(self, time=None, obs_type="continuum", style=None):
        """Plot a full-disc overview with every active region outlined."""
        if time is None:
            time = self._values("MIN(time)")[0]
        if time is None:
            raise ValueError("cannot plot an empty catalog")
        groups = self.select(time=time)
        return Catalog(groups).plot_full_disk(obs_type=obs_type, style=style)


@preferences("out_dir")
def open_catalog(out_dir="ssc_output"):
    """Reopen the saved index, including committed work from interrupted runs."""
    return CatalogIndex(out_dir)
