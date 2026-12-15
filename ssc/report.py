"""Standalone, bounded preview for a catalogue or selection."""

import base64
import json
from collections import Counter
from html import escape
from io import BytesIO
from itertools import islice
from pathlib import Path

from .analysis import REGION, output_columns, region_fields
from .progress import _atomic_text

STYLE = """body{margin:auto;max-width:1150px;background:#f5f7f9;color:#102c40;font:16px/1.55 system-ui;padding:3vw}
header{background:#0d2b40;color:white;padding:26px;border-radius:12px;border-left:6px solid #f5b14c}
h1,h2,h3{line-height:1.2}small{letter-spacing:.12em;color:#ffd294}
section,details{background:white;margin:16px 0;padding:16px;border-radius:10px;overflow:auto}
table{border-collapse:collapse;font:14px system-ui;white-space:nowrap;width:100%}
td,th{padding:9px;text-align:right;border-bottom:1px solid #dde6ec}th{background:#e7eff3}
img{max-width:100%;height:auto}pre{white-space:pre-wrap;overflow-wrap:anywhere}
summary{cursor:pointer;font-weight:600}strong{color:#a23c14}"""


def picture(fig, caption):
    from matplotlib import pyplot as plt

    buf = BytesIO()
    try:
        fig.savefig(buf, format="png", dpi=90, bbox_inches="tight")
    finally:
        plt.close(fig)
    return (
        '<img alt="'
        + escape(caption)
        + '" src="data:image/png;base64,'
        + base64.b64encode(buf.getvalue()).decode()
        + '">'
    )


def table(df):
    if df.empty:
        return "<p>No records in this selection.</p>"
    return df.to_html(
        index=False, border=0, na_rep="—", float_format=lambda x: f"{x:.6g}", escape=True
    )


def render(catalog, path, columns, max_regions):
    import pandas as pd
    from matplotlib import pyplot as plt

    from . import __version__
    from .catalog import Catalog
    from .records import GOOD

    if type(max_regions) is not int or max_regions < 0:
        raise ValueError("max_regions must be a nonnegative integer")
    fields = output_columns(columns)
    path = Path(path)
    if path.suffix.lower() not in {".htm", ".html"}:
        raise ValueError("Choose an HTML filename")
    path.parent.mkdir(parents=True, exist_ok=True)
    info = dict(report_software=__version__, model=catalog.model_info)
    gaps = pd.DataFrame()
    total = len(catalog)
    regions = pd.DataFrame(islice(catalog._region_rows(), 500), columns=REGION)
    if hasattr(catalog, "_connect"):
        summary = catalog.summary()
        with catalog._connect() as db:
            cfg = json.loads(db.execute("SELECT settings FROM run").fetchone()[0])
            cfg.pop("data_dir", None)
            summary.pop("execution", None)
            info.update(settings=cfg, run=summary)
            timings = Counter()
            for (record,) in db.execute("SELECT timings FROM observations"):
                timings.update(json.loads(record))
            info["stage_seconds_run_wide"] = dict(timings)
            info["environments"] = [
                json.loads(row[0])
                for row in db.execute(
                    "SELECT environment FROM segments WHERE environment IS NOT NULL ORDER BY rowid DESC LIMIT 1"
                )
            ]
            gaps = pd.read_sql_query(
                "SELECT slot,status,stage,flags FROM coverage WHERE status NOT IN (?,?,?) OR flags!='[]' ORDER BY slot LIMIT 100",
                db,
                params=GOOD,
            )
        data = next(catalog.iter_measurements(200), pd.DataFrame())
    else:
        summary = {"source": "in-memory", "regions": total}
        data = catalog.measure().head(200)
    source = summary["source"]
    with _atomic_text(path) as out, plt.ioff():
        emit = out.write
        emit(
            '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sheffield Solar Catalog</title><style>'
            + STYLE
            + "</style><body>"
        )
        emit(
            f"<header><small>SHEFFIELD SOLAR CATALOG · {escape(source.upper())}</small><h1>Active-region observations</h1>{total} region records · Times in UTC · SSC {__version__}</header>"
        )
        if source == "synthetic":
            emit("<p><strong>Synthetic demonstration. No trained network was used.</strong></p>")
        if "settings" in info:
            cfg = info["settings"]
            emit(
                f"<p>{escape(cfg['start_utc'])} to {escape(cfg.get('end_utc') or 'single exposure')} · {cfg['cadence']} min cadence</p>"
            )
            emit(
                f"<section><h2>Run coverage</h2>{summary['slots']} requested slots · {summary['gaps']} gaps. First 100 gaps or flagged slots."
                + table(gaps)
                + "</section>"
            )
        emit(
            f"<section><h2>Regions</h2>Showing {len(regions)} of {total}. Each HARP is separate. Shared detections can occur in multiple patches. Areas in MSH and magnetic flux in Mx. <strong>Magnetic measurements and potential-field estimates are experimental.</strong> Unsplit spots have whole-spot measurements only."
        )
        for field, label in [
            ("area_msh", "Whole-spot area (MSH)"),
            ("unsigned_flux_mx", "Unsigned flux (Mx)"),
        ]:
            if field not in fields or regions.empty or not regions[field].notna().any():
                continue
            fig, ax = plt.subplots(figsize=(9, 2.8))
            for (n, h), frame in regions.groupby(["noaa", "harpnum"]):
                ax.scatter(
                    pd.to_datetime(frame.time, format="ISO8601"),
                    frame[field],
                    label=f"{n} / H{h}",
                    s=18,
                )
            ax.set_ylabel(label)
            if regions.harpnum.nunique() <= 6:
                ax.legend(fontsize=8)
            fig.autofmt_xdate()
            emit(picture(fig, label))
        emit(table(regions[region_fields(columns)]) + "</section>")
        emit(
            "<section><h2>Measurements</h2>First 200 image and feature rows. Blank entries indicate unavailable or inapplicable values."
            + table(data.reindex(columns=fields))
            + "</section>"
        )
        emit(
            f"<section><h2>Image sample</h2>First {min(total, max_regions)} regional records with the first available full-disc overview.</section>"
        )
        if info.get("settings", {}).get("extrapolation"):
            from .atmosphere import profile_plot

            structure = catalog.atmospheric_table("magnetic_structure", limit=30)
            model = catalog.atmospheric_table(limit=500)
            decay = catalog.atmospheric_table("decay_index", limit=100)
            emit(
                "<section><h2>Potential field model</h2>Modelled fields in G over fixed footprints. Heights in Mm. Critical heights are diagnostic crossings. Inspect limited_context and other warnings before interpretation."
            )
            emit("<h3>Photospheric structure · first 30 regions</h3>" + table(structure))
            if len(decay):
                first_row = decay.iloc[0]

                def selected(df):
                    return df[(df.time == first_row.time) & (df.harpnum == first_row.harpnum)]

                subset = selected(model)
                emit("<h3>First modelled HARP</h3>")
                if "mean_bh" in subset and (subset.feature == "region").any():
                    emit(
                        picture(
                            profile_plot(subset, selected(decay), "mean_bh"), "Horizontal field (G)"
                        )
                    )
                if selected(decay).decay_index.notna().any():
                    emit(
                        picture(profile_plot(subset, selected(decay), "decay_index"), "Decay index")
                    )
                emit(table(selected(decay)) + table(subset.head(40)))
            emit("</section>")
        first = True
        for g in islice(catalog, max_regions):
            emit(f"<section><h3>NOAA {g.noaa} · HARP {g.harpnum} · {g.time}</h3>")
            try:
                if first:
                    emit(
                        picture(
                            Catalog(catalog.select(time=g.time)).plot_full_disk(),
                            "Continuum overview",
                        )
                    )
                    first = False
                for kind in ["continuum", "magnetogram"]:
                    emit(
                        '<div style="display:inline-block;width:49%">'
                        + picture(g.plot(kind), kind + " with contours")
                        + "</div>"
                    )
            except (FileNotFoundError, OSError, ValueError):
                emit("<p>Preview unavailable. Check input integrity and paths.</p>")
            emit("</section>")
        emit(
            "<details><summary>Processing settings, timings and provenance</summary><pre>"
            + escape(json.dumps(info, indent=2, default=str))
            + "</pre></details>"
        )
        emit(
            "<footer>Cite Sheffield Solar Catalog with the processing version and model identifier. Acknowledge the SDO/HMI team for observational data. Magnetic fields use a radial approximation.</footer></body></html>"
        )
    return path
