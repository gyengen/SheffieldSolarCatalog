"""Regional magnetic products and their streaming and interactive interfaces."""

import csv
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

from .potential import PotentialField, decay, diagnostics, layers, remap, structure

KEY = ["time", "noaa", "harpnum"]
STRUCTURE = [
    "pil_length_mm",
    "strong_pil_length_mm",
    "near_strong_pil_flux_mx",
    "active_positive_flux_mx",
    "active_negative_flux_mx",
    "active_signed_flux_mx",
    "active_unsigned_flux_mx",
    "tilt_deg",
    "polarity_separation_mm",
    "flux_imbalance",
    "mean_gradient_g_mm",
    "valid_fraction",
    "context_fraction",
    "latitude_deg",
    "longitude_deg",
    "step_mm",
    "domain_imbalance",
]
DECAY = ["height_mm", "pil_mean_bh", "decay_index", "h10_mm", "h15_mm", "h20_mm"]
TABLES = ("magnetic_structure", "potential_field", "decay_index")


def fields(table, config):
    body = {
        "magnetic_structure": STRUCTURE,
        "potential_field": ["feature", "spot_id", "height_mm", "n_pixels", *config.columns],
        "decay_index": DECAY,
    }[table]
    return KEY + body + ["device", "quality_flags"]


def clean(row):
    out = {}
    for key, x in row.items():
        if isinstance(x, np.generic):
            x = x.item()
        out[key] = None if isinstance(x, float) and not np.isfinite(x) else x
    return out


def solve(g, cfg, directory=None, show=None):
    """Use a single horizontal spectrum across heights. Retain only profile rows."""
    from .planning import hardware

    device = cfg.device
    if device == "auto":
        try:
            device = hardware("auto")
        except ImportError:
            device = "cpu"
    elif device.startswith("cuda"):
        device = hardware(device)
    raw, roi, xy, d, center = remap(g)
    valid = np.isfinite(raw)
    fraction = valid[roi].mean()
    base = dict(time=str(g.time), noaa=g.noaa, harpnum=g.harpnum, device=device)
    tables = {name: [] for name in TABLES}
    flags = []
    if g.overlap:
        flags.append("overlapping_harp")
    if fraction < 1:
        flags.append("incomplete_boundary")
    if not valid.all():
        flags.append("partial_context")
    if max(raw.shape) * d > 300:
        flags.append("wide_planar_domain")
    b = np.where(valid, raw, 0.0)
    imbalance = b.sum() / abs(b).sum() if b.any() else np.nan
    if abs(imbalance) > 0.1:
        flags.append("flux_imbalance")
    metrics, pil = structure(raw, roi, d)
    summary = dict(
        **base,
        **metrics,
        valid_fraction=fraction,
        context_fraction=valid.mean(),
        latitude_deg=center[0],
        longitude_deg=center[1],
        step_mm=d,
        domain_imbalance=imbalance,
    )
    if fraction < 0.99:
        summary.update(dict.fromkeys(metrics))
        tables["magnetic_structure"].append(
            clean(dict(**summary, quality_flags="|".join(flags + ["model_withheld"])))
        )
        return tables, [], None
    tables["magnetic_structure"].append(
        clean(dict(**summary, quality_flags="|".join(flags) or "ok"))
    )
    targets = []
    for kind in cfg.targets:
        if kind == "region":
            targets.append((kind, 0, np.nonzero(roi)))
            continue
        original = g.label_mask(kind)
        # Nearest-neighbour resampling preserves local feature identities.
        labels = ndi.map_coordinates(original, xy, order=0, mode="nearest")
        labels[~roi] = 0
        for idx in np.unique(original):
            if idx:
                targets.append((kind, int(idx), np.nonzero(labels == idx)))
    energy = np.zeros(len(targets))
    previous = np.zeros_like(energy)
    files = []
    preview = None
    from .measure import SOLAR_RADIUS_KM

    curvature_limit = 0.1 * (SOLAR_RADIUS_KM / 1000.0)
    outer_valid = ndi.binary_fill_holes(valid)
    margin = ndi.distance_transform_edt(np.pad(outer_valid, 1))[1:-1, 1:-1][roi].min() * d
    previous_height = 0
    profile = []
    for j, (h, (x, y, z)) in enumerate(
        zip(cfg.heights_mm, layers(b, d, cfg.heights_mm, device), strict=True)
    ):
        warnings = flags.copy()
        if h > margin:
            warnings.append("limited_context")
        if h >= curvature_limit:
            warnings.append("curvature")
        grad = np.hypot(*np.gradient(z, d))
        if h == show:
            preview = (x, y, z, d)
        if cfg.save_cube and directory is not None:
            folder = Path(directory) / f"H{g.harpnum}_{g.time:%Y%m%dT%H%M%S_%f}"
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"layer_{j:04d}.npz"
            np.savez_compressed(
                path,
                bx=x,
                by=y,
                bz=z,
                step_mm=d,
                height_mm=h,
                center_deg=center,
                valid_boundary=valid,
                footprint=roi,
            )
            files.append(path)
        for i, (kind, idx, coords) in enumerate(targets):
            count = len(coords[0])
            row = dict(**base, feature=kind, spot_id=idx, height_mm=h, n_pixels=count)
            if count:
                measures = diagnostics(x, y, z, grad, coords, d)
                density = measures["energy_density"]
                energy[i] += (
                    (density + previous[i]) / 2 * count * d * d * (h - previous_height) * 1e24
                )
                previous[i] = density
                row.update(measures, potential_energy_erg=energy[i])
            row["quality_flags"] = (
                "|".join(warnings + ([] if count else ["unresolved_footprint"])) or "ok"
            )
            tables["potential_field"].append(clean(row))
        previous_height = h
        profile.append((np.hypot(x[pil], y[pil]).mean() if pil.any() else np.nan, warnings))
    n, crossings = decay(cfg.heights_mm, [p[0] for p in profile])
    suspect = any(v > margin or v >= curvature_limit for v in crossings.values())
    for h, (bh, warnings), value in zip(cfg.heights_mm, profile, n, strict=True):
        if suspect:
            warnings = warnings + ["crossing_limited"]
        if not pil.any():
            warnings = warnings + ["no_pil"]
        if h > 0 and not np.isfinite(value):
            warnings = warnings + ["undefined_index"]
        tables["decay_index"].append(
            clean(
                dict(
                    **base,
                    height_mm=h,
                    pil_mean_bh=bh,
                    decay_index=value,
                    **crossings,
                    quality_flags="|".join(warnings) or "ok",
                )
            )
        )
    return tables, files, preview


def compute(catalog, settings, staging):
    cfg = PotentialField(**settings)
    catalog.magnetic_records = []
    products = []
    for g in catalog:
        rows, files, _ = solve(g, cfg, staging)
        catalog.magnetic_records.append((g.noaa, g.harpnum, json.dumps(rows, allow_nan=False)))
        products.extend(files)
    return products


def records(db, where, args, table):
    if table not in TABLES:
        raise ValueError(f"Choose from {TABLES}")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='atmosphere'").fetchone():
        return
    for (payload,) in db.execute(
        "SELECT payload FROM atmosphere" + where + " ORDER BY time,noaa,harpnum", args
    ):
        yield from json.loads(payload)[table]


def publish(directory, formats, cfg, source, connection=None):
    """Write the selected columns without materialising a full observing run."""
    import sqlite3
    from contextlib import ExitStack, closing

    from .parquet import write
    from .progress import _atomic_text

    files = []
    with ExitStack() as stack:
        if "sqlite" in formats and connection is None:
            connection = stack.enter_context(closing(sqlite3.connect(directory / "catalog.sqlite")))
            stack.enter_context(connection)
        for name in TABLES:
            names = fields(name, cfg)

            def tuples(name=name, names=names):
                for row in source(name):
                    yield tuple(row.get(k) for k in names)

            if connection is not None:
                types = dict.fromkeys(["time", "feature", "quality_flags", "device"], "TEXT")
                types.update(dict.fromkeys(["noaa", "harpnum", "spot_id", "n_pixels"], "INTEGER"))
                ddl = ",".join(k + " " + types.get(k, "REAL") for k in names)
                connection.execute(f"CREATE TABLE {name} ({ddl})")
                connection.executemany(
                    f"INSERT INTO {name} VALUES(" + ",".join("?" * len(names)) + ")", tuples()
                )
            if "csv" in formats:
                path = directory / (name + ".csv")
                with _atomic_text(path) as stream:
                    writer = csv.writer(stream)
                    writer.writerow(names)
                    writer.writerows(tuples())
                files.append(path)
            if "parquet" in formats:
                files.append(write(directory / (name + ".parquet"), names, tuples()))
    return files


class Profiles:
    """Post-process retained HARP masks and original maps without running U-Net."""

    def __init__(self, catalog, config, out_dir=None):
        self.catalog = catalog
        self.config = config
        if config.save_cube and out_dir is None:
            raise ValueError("Set out_dir to store field layers")
        self.rows = {name: [] for name in TABLES}
        target = Path(out_dir) if out_dir is not None else None
        if target is not None:
            target.mkdir(parents=True, exist_ok=True)
            if any(target.iterdir()):
                raise FileExistsError("Use a fresh profile directory")
        for g in catalog:
            tables, _, _ = solve(g, config, target)
            for name in TABLES:
                self.rows[name].extend(tables[name])
        if target is not None:
            publish(target, ("csv",), config, self.rows.__getitem__)
            (target / "settings.json").write_text(json.dumps(asdict(config), indent=2))

    def measure(self, table="potential_field"):
        import pandas as pd

        return pd.DataFrame(self.rows[table], columns=fields(table, self.config))

    def plot(self, height_mm, component="bz", index=0):
        from matplotlib import pyplot as plt

        if (
            component not in ("bx", "by", "bz", "bh", "b")
            or height_mm not in self.config.heights_mm
        ):
            raise ValueError("Choose an available component and height")
        g = self.catalog[index]
        _, _, image = solve(g, self.config, show=height_mm)
        if image is None:
            raise ValueError("Model withheld for this boundary")
        x, y, z, d = image
        values = {
            "bx": x,
            "by": y,
            "bz": z,
            "bh": np.hypot(x, y),
            "b": np.hypot(np.hypot(x, y), z),
        }[component]
        h, w = z.shape
        fig, ax = plt.subplots()
        art = ax.imshow(
            values,
            origin="lower",
            extent=(-w * d / 2, w * d / 2, -h * d / 2, h * d / 2),
            cmap="RdBu_r",
        )
        fig.colorbar(art, ax=ax, label="G")
        ax.set(
            xlabel="West (Mm)",
            ylabel="North (Mm)",
            title=f"Experimental potential {component} · H{g.harpnum} · {height_mm} Mm",
        )
        return fig

    def plot_profile(self, metric="mean_bh", *, feature="region", spot_id=0):
        return profile_plot(self.measure(), self.measure("decay_index"), metric, feature, spot_id)

    def plot_decay_index(self):
        return self.plot_profile("decay_index")


def profile_plot(frame, decay, metric, feature="region", spot_id=0):
    from matplotlib import pyplot as plt

    df = (
        decay
        if metric == "decay_index"
        else frame[(frame.feature == feature) & (frame.spot_id == spot_id)]
    )
    if metric not in df or df.empty:
        raise ValueError("No matching profile or measurement")
    fig, ax = plt.subplots(figsize=(7, 3))
    for (t, h), part in df.groupby(["time", "harpnum"]):
        ax.plot(part.height_mm, part[metric], ".-", label=f"H{h} · {t}")
    if len(ax.lines) <= 5:
        ax.legend(fontsize=7)
    ax.set(xlabel="Height (Mm)", ylabel=metric, title="Experimental potential field model")
    fig.tight_layout()
    return fig
