"""Output selection and active-region summaries based on disjoint whole spots."""

from .metrics import FIELD, FLUX, QUALITY, SHAPE

KEYS = ["time", "noaa", "harpnum", "feature", "spot_id", "obs_type"]
PRESETS = {
    "basic": [
        "area_msh",
        "area_km2",
        "lat_deg",
        "lon_deg",
        "unsigned_flux_mx",
        "quality_flags",
        "area_method",
    ],
    "magnetic": ["area_msh", "mean", "unit", *FIELD, "quality_flags"],
    "morphology": [
        "area_msh",
        *SHAPE,
        "intensity_contrast",
        "boundary_intensity",
        "intensity_skewness",
        "intensity_excess_kurtosis",
        "quality_flags",
    ],
    "quality": ["valid_fraction", *QUALITY],
}
_INTENSITY_ONLY = frozenset(
    {
        "background_intensity",
        "intensity_contrast",
        "boundary_intensity",
        "intensity_skewness",
        "intensity_excess_kurtosis",
    }
)
_CHANNEL_STATS = ["quantity", "unit", "sum", "mean", "min", "max", "std"]


def _use_magnetic_stats(columns, fields):
    if columns == "magnetic":
        return True
    if columns == "all":
        return False
    requested = set(fields)
    return bool(
        requested & set(FIELD)
        and requested & set(_CHANNEL_STATS)
        and not (requested & _INTENSITY_ONLY)
    )


def output_columns(columns="basic"):
    """Return public CSV fields, keeping identification and area provenance."""
    from .catalog import COLUMNS

    if isinstance(columns, str):
        if columns == "all":
            return COLUMNS.copy()
        if columns not in PRESETS:
            raise ValueError(
                f"Choose a columns preset {list(PRESETS) + ['all']} or a list of names"
            )
        columns = PRESETS[columns]
    if not isinstance(columns, (list, tuple)) or not columns:
        raise ValueError("columns must be a preset or a nonempty list")
    for field in columns:
        if field not in COLUMNS:
            raise ValueError(f"Unknown column {field!r}. See ssc.output_columns('all')")
    return list(dict.fromkeys([*KEYS, *columns, "area_method"]))


def table_columns(columns, sqlite=False):
    fields = output_columns(columns)
    return list(dict.fromkeys(["spot_key", *fields])) if sqlite else fields


REGION = ["time", "noaa", "harpnum", "spots", "umbrae", "area_msh", *FLUX, "quality_flags"]
REGION_ENRICHED = [
    "time",
    "noaa",
    "harpnum",
    "spots",
    "umbrae",
    "unsplit_spots",
    "area_msh",
    "area_km2",
    "largest_spot_fraction",
    *FLUX,
    "flux_imbalance",
    "x_arcsec",
    "y_arcsec",
    "r_arcsec",
    "lat_deg",
    "lcm_deg",
    "lon_deg",
    "mu_aw",
    "x_arcsec_min",
    "x_arcsec_max",
    "y_arcsec_min",
    "y_arcsec_max",
    "contrast_aw",
    "mean_field_g",
    "quality_flags",
]


def region_fields(columns):
    fields = output_columns(columns)
    return [k for k in REGION if k in REGION[:5] or k in fields or k == "quality_flags"]


def _is_finite(val):
    import math

    return (
        val is not None
        and isinstance(val, (int, float))
        and not isinstance(val, bool)
        and math.isfinite(val)
    )


def _weighted_mean(pairs):
    import math

    if not pairs:
        return None
    wsum = sum(w for _, w in pairs)
    if wsum <= 0.0 or not math.isfinite(wsum):
        return None
    return sum(v * w for v, w in pairs) / wsum


def _circular_weighted_mean_deg(pairs):
    import math

    if not pairs:
        return None
    wsum = sum(w for _, w in pairs)
    if wsum <= 0.0 or not math.isfinite(wsum):
        return None
    s = sum(w * math.sin(math.radians(deg)) for deg, w in pairs)
    c = sum(w * math.cos(math.radians(deg)) for deg, w in pairs)
    if abs(s) < 1e-15 and abs(c) < 1e-15:
        return None
    deg = math.degrees(math.atan2(s, c)) % 360.0
    return 0.0 if deg >= 360.0 else deg


def _total(rows, field, count):
    import math

    values = [r.get(field) for r in rows]
    if len(values) != count or any(x is None or not math.isfinite(x) for x in values):
        return None
    return sum(values, 0.0)


def aggregate(key, rows):
    """Avoid duplicate image rows and nested features. Empty numbered patches count as zero."""
    outer = [r for r in rows if r["feature"] == "whole_spot"]
    light = [r for r in outer if r["obs_type"] == "continuum"]
    mag = [r for r in outer if r["obs_type"] == "magnetogram"]
    n = len(light)
    cores = sum(r["feature"] == "umbra" and r["obs_type"] == "continuum" for r in rows)
    flags = {
        flag
        for row in rows
        for flag in (row.get("quality_flags") or "unassessed").split("|")
        if flag != "ok"
    }
    return (
        *key,
        n,
        cores,
        _total(light, "area_msh", n),
        *(_total(mag, f, n) for f in FLUX),
        "|".join(sorted(flags)) or ("ok" if n else "no_spots"),
    )


def aggregate_enriched(key, rows):
    """Aggregate one HARP/NOAA/exposure into the 28-column regions_enriched record.

    Uses disjoint whole_spot continuum rows for counts, areas, geometry and
    contrast, and joins magnetogram rows on feature_id for flux and mean_field_g.
    Propagates unavailable contributions as None and keeps quiet patches with
    None geometry, ratios and centroid bounds.
    """
    import math

    outer = [r for r in rows if r["feature"] == "whole_spot"]
    light = [r for r in outer if r["obs_type"] == "continuum"]
    mag = [r for r in outer if r["obs_type"] == "magnetogram"]
    n = len(light)
    cores = sum(r["feature"] == "umbra" and r["obs_type"] == "continuum" for r in rows)
    unsplit = sum(
        1
        for r in light
        if "unsplit" in {t.strip() for t in (r.get("quality_flags") or "").split("|")}
    )
    area_msh = _total(light, "area_msh", n)
    area_km2 = _total(light, "area_km2", n)
    flux_vals = tuple(_total(mag, f, n) for f in FLUX)
    signed_flux, unsigned_flux = flux_vals[2], flux_vals[3]
    flags = {
        flag
        for row in rows
        for flag in (row.get("quality_flags") or "unassessed").split("|")
        if flag != "ok"
    }
    flag_text = "|".join(sorted(flags)) or ("ok" if n else "no_spots")
    if n == 0:
        return (
            *key,
            0,
            0,
            0,
            area_msh,
            area_km2,
            None,
            *flux_vals,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            flag_text,
        )

    largest = (
        max(float(r["area_msh"]) for r in light) / area_msh
        if area_msh is not None and area_msh > 0.0
        else None
    )
    imbalance = (
        signed_flux / unsigned_flux
        if signed_flux is not None and unsigned_flux is not None and unsigned_flux > 0.0
        else None
    )

    def weighted_field(col):
        pairs = [
            (float(r[col]), float(r["area_msh"]))
            for r in light
            if _is_finite(r.get(col))
            and _is_finite(r.get("area_msh"))
            and float(r["area_msh"]) > 0.0
        ]
        return pairs if len(pairs) == n else []

    x_aw = _weighted_mean(weighted_field("x_arcsec"))
    y_aw = _weighted_mean(weighted_field("y_arcsec"))
    r_aw = math.hypot(x_aw, y_aw) if x_aw is not None and y_aw is not None else None
    lat_aw = _weighted_mean(weighted_field("lat_deg"))
    lcm_aw = _weighted_mean(weighted_field("lcm_deg"))
    lon_aw = _circular_weighted_mean_deg(weighted_field("lon_deg"))
    mu_aw = _weighted_mean(weighted_field("mu"))
    contrast_aw = _weighted_mean(weighted_field("intensity_contrast"))

    valid_mag_units = ("g", "gauss", "mx/cm2", "mx/cm^2")
    mag_lookup = {}
    for r in mag:
        unit = str(r.get("unit") or "").strip().lower()
        if (
            r.get("feature_id")
            and _is_finite(r.get("mean"))
            and (not unit or unit in valid_mag_units)
        ):
            mag_lookup[r["feature_id"]] = float(r["mean"])
    mag_pairs = [
        (mag_lookup[r["feature_id"]], float(r["area_msh"]))
        for r in light
        if r.get("feature_id") in mag_lookup
        and _is_finite(r.get("area_msh"))
        and float(r["area_msh"]) > 0.0
    ]
    mean_field_g = _weighted_mean(mag_pairs) if len(mag_pairs) == n else None

    xs = [float(r["x_arcsec"]) for r in light if _is_finite(r.get("x_arcsec"))]
    ys = [float(r["y_arcsec"]) for r in light if _is_finite(r.get("y_arcsec"))]
    x_min, x_max = (min(xs), max(xs)) if len(xs) == n else (None, None)
    y_min, y_max = (min(ys), max(ys)) if len(ys) == n else (None, None)
    return (
        *key,
        n,
        cores,
        unsplit,
        area_msh,
        area_km2,
        largest,
        *flux_vals,
        imbalance,
        x_aw,
        y_aw,
        r_aw,
        lat_aw,
        lcm_aw,
        lon_aw,
        mu_aw,
        x_min,
        x_max,
        y_min,
        y_max,
        contrast_aw,
        mean_field_g,
        flag_text,
    )


def region_rows(db, where, args, aggregator=aggregate):
    """Merge two ordered cursors with bounded memory, including quiet regions."""
    from itertools import groupby
    from operator import itemgetter

    order = " ORDER BY time,noaa,harpnum"
    keys = db.execute("SELECT time,noaa,harpnum FROM regions" + where + order, args)
    cursor = db.execute("SELECT * FROM spots" + where + order, args)
    names = [c[0] for c in cursor.description]
    rows = (dict(zip(names, row, strict=True)) for row in cursor)
    groups = groupby(rows, itemgetter("time", "noaa", "harpnum"))
    k, g = next(groups, (None, None))
    for key in keys:
        if key == k:
            yield aggregator(key, list(g))
            k, g = next(groups, (None, None))
        else:
            yield aggregator(key, [])


def project_regions(rows, fields):
    indices = [REGION.index(f) for f in fields]
    for r in rows:
        yield tuple(r[i] for i in indices)


def save_regions(db, rows, fields, table="regions"):
    types = {
        "time": "TEXT",
        "quality_flags": "TEXT",
        "noaa": "INTEGER",
        "harpnum": "INTEGER",
        "spots": "INTEGER",
        "umbrae": "INTEGER",
        "unsplit_spots": "INTEGER",
    }
    ddl = ",".join(k + " " + types.get(k, "REAL") for k in fields)
    db.execute(f"CREATE TABLE {table}(" + ddl + ", PRIMARY KEY(time,noaa,harpnum))")
    data = project_regions(rows, fields) if table == "regions" else rows
    db.executemany(
        f"INSERT INTO {table} VALUES(" + ",".join("?" * len(fields)) + ")",
        data,
    )


class Analysis:
    def extrapolate(self, *, out_dir=None, **options):
        """Compute profiles from the selection and original maps, without inference."""
        from .atmosphere import Profiles
        from .potential import PotentialField

        return Profiles(self, PotentialField(**options), out_dir)

    def _region_rows(self, aggregator=aggregate):
        if hasattr(self, "_connect"):
            with self._connect() as db:
                yield from region_rows(db, *self._where(), aggregator=aggregator)
        else:
            for group in self:
                yield aggregator(
                    (group.time, group.noaa, group.harpnum), group.measure().to_dict("records")
                )

    def regions(self):
        """One record per HARP, NOAA and exposure, including quiet regions."""
        import pandas as pd

        df = pd.DataFrame(self._region_rows(), columns=REGION)
        df["time"] = pd.to_datetime(df.time, format="ISO8601")
        return df

    def regions_enriched(self):
        """Enriched group-level table (28 columns), including quiet regions."""
        import pandas as pd

        df = pd.DataFrame(self._region_rows(aggregator=aggregate_enriched), columns=REGION_ENRICHED)
        df["time"] = pd.to_datetime(df.time, format="ISO8601")
        return df

    def _features(self, feature, columns):
        import pandas as pd

        fields = [f for f in output_columns(columns) if f != "obs_type"]
        if feature == "umbra" and "parent_spot_id" not in fields:
            fields.append("parent_spot_id")
        data = self.measure()
        if feature:
            data = data[data.feature == feature]
        light = data[data.obs_type == "continuum"].copy()
        mag = data[data.obs_type == "magnetogram"].set_index("feature_id")
        # Magnetic presets and purely magnetic column lists use magnetogram
        # statistics and quantity; other views keep continuum statistics and
        # join magnetic flux diagnostics by the shared feature ID.
        detail = _CHANNEL_STATS if _use_magnetic_stats(columns, fields) else []
        for field in FIELD + detail:
            if field in mag:
                light[field] = light.feature_id.map(mag[field])
        if "quality_flags" in mag:
            light["quality_flags"] = [
                combine_flags(a, b)
                for a, b in zip(
                    light.quality_flags, light.feature_id.map(mag.quality_flags), strict=True
                )
            ]
        return pd.DataFrame(light.reindex(columns=fields)).reset_index(drop=True)

    def spots(self, columns="basic"):
        """One row per whole spot. Join magnetic flux to the continuum geometry."""
        return self._features("whole_spot", columns)

    def umbrae(self, columns="basic"):
        """One row per umbral core with its local parent identifier."""
        return self._features("umbra", columns)

    def quality_report(self):
        """Return diagnostics for each mask with flags combined across both images."""
        return self._features(None, [*PRESETS["quality"], "flux_valid_fraction"])

    def plot_evolution(self, metric="area_msh", ax=None):
        """Plot each HARP separately without interpolating missing observations."""
        import matplotlib.pyplot as plt

        if metric not in ["spots", "umbrae", "area_msh", *FLUX]:
            raise ValueError("Select a regional count, area or flux")
        if ax is None:
            _, ax = plt.subplots()
        for (n, h), df in self.regions().groupby(["noaa", "harpnum"]):
            df = df.sort_values("time")
            ax.plot(df.time, df[metric], ".", label=f"{n} / H{h}")
        if ax.lines:
            ax.legend()
        ax.set(xlabel="Time (UTC)", ylabel=metric)
        return ax.figure

    def report(self, path="report.html", *, columns="basic", max_regions=20):
        """Write a self-contained HTML preview, with a bounded image sample."""
        from .report import render

        return render(self, path, columns, max_regions)


def combine_flags(a, b):
    flags = {f for v in (a, b) if isinstance(v, str) for f in v.split("|") if f != "ok"}
    return "|".join(sorted(flags)) or "ok"
