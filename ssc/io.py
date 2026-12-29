"""Writing results to disk: tables (csv, sqlite), figures (png, pdf), FITS."""

from __future__ import annotations

import json
import logging
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

import numpy as np

log = logging.getLogger("ssc")

TABLE_FORMATS = {"csv", "sqlite", "parquet"}
FIGURE_FORMATS = {"png", "pdf"}
ALL_FORMATS = TABLE_FORMATS | FIGURE_FORMATS | {"fits", "html"}


def region_path(out_dir, time, noaa, obs_type, ext) -> Path:
    """``<out_dir>/AR<date>/<ext>/hmi.ssc.<NOAA>.<obs_type>.<time>.<ext>``
    (the file naming of the original SSC archive)."""
    folder = Path(out_dir) / f"AR{time:%Y-%m-%d}" / ext
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"hmi.ssc.{noaa}.{obs_type}.{time:%Y%m%d_%H%M%S_%f}.{ext}"


def full_disk_path(out_dir, time, obs_type, ext) -> Path:
    return region_path(out_dir, time, "full_disk", obs_type, ext)


# ------------------------------------------------------------------- tables
def write_csv(df, path):
    df.to_csv(path, index=False)
    return Path(path)


def write_sqlite(df, path, table="spots"):
    """Write ``df`` to an SQLite table keyed by ``spot_key``.

    Re-running with the same data replaces rows instead of duplicating them.
    """
    path = Path(path)
    con = sqlite3.connect(path)
    try:
        with con:
            con.execute("BEGIN IMMEDIATE")
            _store_table(con, df, table)
    finally:
        con.close()
    return path


def _store_table(con, df, table="spots", *, schema="main"):
    """Create or update measurements inside the caller's transaction."""
    import pandas as pd

    cols = list(df.columns)
    if "spot_key" not in cols or df["spot_key"].isna().any():
        raise ValueError("every SQLite row needs a spot_key")
    if df["spot_key"].duplicated().any():
        raise ValueError("duplicate spot_key in this export would overwrite measurements")
    types = {
        "spot_key": "TEXT PRIMARY KEY",
        "obs_type": "TEXT",
        "feature": "TEXT",
        "feature_id": "TEXT",
        "area_method": "TEXT",
        "quality_flags": "TEXT",
        "umbra_count": "INTEGER",
        "has_umbra": "INTEGER",
        "touches_boundary": "INTEGER",
        "quantity": "TEXT",
        "unit": "TEXT",
        "n_pixels": "INTEGER",
        "n_valid": "INTEGER",
        "harpnum": "INTEGER",
        "time": "TEXT",
        "noaa": "INTEGER",
        "spot_id": "INTEGER",
        "parent_spot_id": "INTEGER",
    }

    def quote(name):
        return '"' + str(name).replace('"', '""') + '"'

    ddl = ", ".join(f"{quote(c)} {types.get(c, 'REAL')}" for c in cols)

    def sqlite_value(value, column):
        if value is None:
            return None
        if isinstance(value, np.generic):
            value = value.item()
        missing = pd.isna(value)
        if isinstance(missing, (bool, np.bool_)) and missing:
            return None
        if hasattr(value, "to_pydatetime"):
            value = value.to_pydatetime()
        if isinstance(value, (datetime, date)):
            return value.isoformat(sep=" ") if isinstance(value, datetime) else value.isoformat()
        if column == "time":
            return str(value)
        if isinstance(value, (str, int, float, bytes)):
            return value
        raise TypeError(f"unsupported SQLite value {type(value).__name__} in {column!r}")

    records = [
        tuple(sqlite_value(v, c) for c, v in zip(cols, row, strict=True))
        for row in df.itertuples(index=False, name=None)
    ]
    table_sql = f"{quote(schema)}.{quote(table)}"
    con.execute(f"CREATE TABLE IF NOT EXISTS {table_sql} ({ddl})")
    # Migrate additive changes in place. A legacy row has no known
    # parent, so leave that column NULL until the observation is rerun.
    columns = list(con.execute(f"PRAGMA {quote(schema)}.table_info({quote(table)})"))
    if [row[1] for row in columns if row[5]] != ["spot_key"]:
        raise ValueError("incompatible SQLite primary key. Use a new output directory")
    existing = {row[1]: row[2].upper() for row in columns}
    # Avoid appending corrected measurements to an unversioned area table.
    if "area_method" in cols and "area_msh" in existing and "area_method" not in existing:
        if con.execute(f"SELECT 1 FROM {table_sql} LIMIT 1").fetchone():
            raise ValueError("Legacy area table. Save corrected measurements in a new database.")
    for column in cols:
        expected = types.get(column, "REAL").split()[0]
        if column not in existing:
            con.execute(f"ALTER TABLE {table_sql} ADD COLUMN {quote(column)} {expected}")
        elif existing[column] != expected:
            raise ValueError(f"incompatible SQLite type for {column}. Use a new output directory")
    marks = ",".join("?" * len(cols))
    names = ",".join(quote(c) for c in cols)
    updates = ", ".join(f"{quote(c)}=excluded.{quote(c)}" for c in cols if c != "spot_key")
    action = f"UPDATE SET {updates}" if updates else "NOTHING"
    con.executemany(
        f"INSERT INTO {table_sql} ({names}) VALUES ({marks}) ON CONFLICT(spot_key) DO {action}",
        records,
    )


# --------------------------------------------------------------------- FITS
_SKIP_KEYS = {
    "xtension",
    "source",
    "keycomments",
    "lutquery",
    "distcoef",
    "rotcoef",
    "codever0",
    "codever1",
    "codever2",
    "codever3",
    "history",
    "comment",
    "blank",
    "bzero",
    "bscale",
    "checksum",
    "datasum",
}


def write_group_fits(group, obs_type, path):
    """Region cutout + umbra / penumbra label masks + lat / lon grids.

    Extensions: primary = cutout, then UMBRA, WHOLE_SPOT and PENUMBRA_ONLY (spot ids
    1, 2, ...), ``LAT`` and ``LON`` (Stonyhurst degrees).
    """
    from astropy.io import fits

    from . import __version__
    from .measure import AREA_METHOD, COMPARISON_AREA_METHOD, SOLAR_RADIUS_KM

    sub = group.cutout(obs_type)
    hdr = fits.Header()
    for key, value in sub.meta.items():
        if key in _SKIP_KEYS:
            continue
        try:
            hdr[key] = value
        except (TypeError, ValueError) as exc:
            log.debug("skipping unsupported FITS header %s: %s", key, exc)
    hdr["source"] = "Sheffield Solar Catalog"
    hdr["NOAA"] = group.noaa
    hdr["HARPNUM"] = group.harpnum
    hdr["SSCVERS"] = __version__
    if obs_type == "magnetogram":
        hdr["MAGSTAT"] = "experimental"
    if group.unsplit_ids is not None:
        hdr["UMBMETH"] = "K-means"
        hdr["NUNSPLIT"] = len(group.unsplit_ids)
        hdr.add_history("Unsplit spots appear in WHOLE_SPOT only.")
    hdr.update(sub.wcs.to_header())
    hdr["BUNIT"] = str(sub.meta.get("bunit") or "unknown")
    hdr["BTYPE"] = "Estimated radial field" if obs_type == "magnetogram" else "Corrected continuum"
    hdr["AREAMETH"] = (AREA_METHOD, "Primary area estimator")
    hdr["AREACOMP"] = (COMPARISON_AREA_METHOD, "Comparison area estimator")
    hdr["AREARAD"] = (SOLAR_RADIUS_KM, "Solar radius for area conversion in km")
    hdr.add_history("SSC north-up. NaN support retained.")
    hdr.add_history("Surface area uses the full heliographic Jacobian at each pixel.")
    hdr.add_history(
        "Radial estimate from LOS." if obs_type == "magnetogram" else "Limb-darkening corrected."
    )
    hdr.add_history("WHOLE_SPOT includes umbrae. PENUMBRA_ONLY excludes all umbrae.")
    (x0, y0), (x1, y1) = group.roi
    hdr["bl_x"], hdr["bl_y"] = int(x0), int(y0)
    hdr["tr_x"], hdr["tr_y"] = int(x1), int(y1)

    lat, lon, _ = group.grid(obs_type)
    group._grids.pop(obs_type, None)
    hdus = [fits.PrimaryHDU(header=hdr, data=np.array(sub.data, dtype=float))]
    for name, data, unit in [
        ("UMBRA", group.label_mask("umbra"), "1"),
        ("WHOLE_SPOT", group.label_mask("whole_spot"), "1"),
        ("PENUMBRA_ONLY", group.label_mask("penumbra_only"), "1"),
        ("LAT", lat.astype(np.float32), "deg"),
        ("LON", lon.astype(np.float32), "deg"),
    ]:
        wcs = sub.wcs.to_header()
        wcs["BUNIT"] = unit
        if unit == "deg":
            wcs["HGLFRAME"] = "Stonyhurst"
        hdus.append(fits.ImageHDU(data, header=wcs, name=name))
    fits.HDUList(hdus).writeto(path, overwrite=True, checksum=True, output_verify="silentfix")
    return Path(path)


# -------------------------------------------------------------- everything
def normalize_formats(formats):
    formats = (formats,) if isinstance(formats, str) else tuple(formats)
    if not all(isinstance(f, str) for f in formats):
        raise ValueError("formats must contain names such as csv, png or sqlite")
    if "parquet" in formats:
        from importlib.util import find_spec

        if find_spec("pyarrow") is None:
            raise ImportError(
                'Install Parquet support with python -m pip install "sheffield-solar-catalog[parquet]"'
            )
    unknown = set(formats) - ALL_FORMATS
    if unknown:
        raise ValueError(f"unknown format(s) {sorted(unknown)}; choose from {sorted(ALL_FORMATS)}")
    return tuple(sorted(set(formats)))


def save_catalog(
    catalog, out_dir: Path, formats, style, full_disk=False, columns="basic", include_regions=True
):
    formats = normalize_formats(formats)
    out_dir.mkdir(parents=True, exist_ok=True)
    from .analysis import region_fields, table_columns
    from .parquet import write

    if type(include_regions) is not bool:
        raise TypeError("include_regions must be boolean")
    table_columns(columns)
    written = []
    if "html" in formats:
        written.append(catalog.report(out_dir / "report.html", columns=columns))
    if include_regions and len(catalog) and set(formats) & TABLE_FORMATS:
        from .analysis import REGION_ENRICHED

        summary = catalog.regions()[region_fields(columns)]
        enriched = catalog.regions_enriched()
        if "parquet" in formats:
            written.append(
                write(
                    out_dir / "regions.parquet",
                    list(summary),
                    summary.itertuples(index=False, name=None),
                )
            )
            written.append(
                write(
                    out_dir / "regions_enriched.parquet",
                    REGION_ENRICHED,
                    enriched.itertuples(index=False, name=None),
                )
            )
        if "csv" in formats:
            written.append(write_csv(summary, out_dir / "regions.csv"))
            written.append(write_csv(enriched, out_dir / "regions_enriched.csv"))
        if "sqlite" in formats:
            import sqlite3
            from contextlib import closing

            with closing(sqlite3.connect(out_dir / "catalog.sqlite")) as db:
                summary.to_sql("regions", db, index=False, if_exists="replace")
                enriched.to_sql("regions_enriched", db, index=False, if_exists="replace")

    if set(formats) & TABLE_FORMATS:
        table = catalog.measure()
        if "parquet" in formats:
            fields = table_columns(columns)
            written.append(
                write(
                    out_dir / "catalog.parquet",
                    fields,
                    table[fields].itertuples(index=False, name=None),
                )
            )
        if "csv" in formats:
            written.append(write_csv(table[table_columns(columns)], out_dir / "catalog.csv"))
        if "sqlite" in formats:
            written.append(
                write_sqlite(table[table_columns(columns, True)], out_dir / "catalog.sqlite")
            )

    written.extend(write_products(catalog, out_dir, formats, style, full_disk))

    if catalog.model_info:
        from . import __version__
        from .dictionary import exported_definitions
        from .provenance import measurement_status

        manifest = {
            "software": "Sheffield Solar Catalog",
            "software_version": __version__,
            "columns": columns,
            "include_regions": include_regions,
            "segmentation_method": "reference U-Net plus fixed K-means umbra separation",
            "measurement_status": measurement_status(),
            "field_definitions": exported_definitions(columns, include_regions, formats),
            "model": catalog.model_info,
        }
        path = out_dir / "catalog_metadata.json"
        path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        written.append(path)
    return written


@contextmanager
def _figure(plot, *args):
    """Release a figure even when a plotting method fails during construction."""
    import matplotlib.pyplot as plt

    existing = set(plt.get_fignums())
    try:
        yield plot(*args)
    finally:
        # A failed SunPy draw can leave a registered figure without returning it.
        for number in set(plt.get_fignums()) - existing:
            plt.close(number)


def write_products(catalog, out_dir, formats, style, full_disk):
    """Write region products separately from run-wide tables and metadata."""
    written = []
    per_region = set(formats) & (FIGURE_FORMATS | {"fits"})
    if not per_region:
        return written
    import matplotlib.pyplot as plt

    with plt.ioff():
        for group in catalog:
            for obs_type in group.images:
                identity = f"{group.noaa}.H{group.harpnum}"
                figures = sorted(per_region & FIGURE_FORMATS)
                try:
                    if "fits" in per_region:
                        path = region_path(out_dir, group.time, identity, obs_type, "fits")
                        written.append(write_group_fits(group, obs_type, path))
                    if figures:
                        with _figure(group.plot, obs_type, style) as fig:
                            for ext in figures:
                                path = region_path(out_dir, group.time, identity, obs_type, ext)
                                dpi = style.png_dpi if ext == "png" else style.pdf_dpi
                                fig.savefig(path, bbox_inches="tight", dpi=dpi)
                                written.append(path)
                except Exception:
                    if catalog.strict:
                        raise
                    log.warning("Could not write region %s", identity, exc_info=True)

        figures = sorted(per_region & FIGURE_FORMATS)
        if full_disk and catalog and figures:
            for stamp in catalog.times:
                for obs_type in catalog[0].images:
                    with _figure(catalog.plot_full_disk, stamp, obs_type, style) as fig:
                        for ext in figures:
                            path = full_disk_path(out_dir, stamp, obs_type, ext)
                            fig.savefig(path, bbox_inches="tight", dpi=style.full_disk_dpi)
                            written.append(path)
    return written
