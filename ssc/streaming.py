"""Process one observation at a time. Preserve the last committed result on failure."""

from __future__ import annotations

import gc
import json
import logging
import os
import uuid
import warnings
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from . import io, neural, pipeline
from .catalog import Catalog
from .index import index_path, open_catalog
from .params import PlotStyle
from .planning import hardware
from .progress import session
from .provenance import source_digest
from .records import records

log = logging.getLogger("ssc")


def destination(directory, resume):
    """Use an empty child for a fresh run in a populated destination."""
    if directory.exists() and any(directory.iterdir()):
        if not resume:
            return directory / ("run-" + uuid.uuid4().hex)
        if not index_path(directory).exists() and any(directory.glob("catalog*")):
            raise ValueError(
                "Existing exports without a streaming index. Use a new out_dir or resume=False."
            )
    return directory


def settings(p):
    from . import __version__
    from .planning import new_settings

    result = dict(
        version=__version__,
        extrapolation=new_settings(p),
        source_sha256=source_digest(),
        start_utc=p["start"].isoformat(),
        end_utc=p["end"].isoformat() if p["end"] else None,
        cadence=int(p["cadence"]),
        data_dir=str(p["data_dir"]),
        device=p["device"],
        formats=list(p["formats"]),
        columns=p["columns"],
        include_regions=p["include_regions"],
        full_disk=p["full_disk"],
        quality=p["quality"],
        source="local" if p["local"] else "JSOC",
        style=asdict(p["style"] or PlotStyle()) if set(p["formats"]) & io.FIGURE_FORMATS else None,
        harp_tolerance_minutes=float(p["harp_tolerance_minutes"]),
        export_method=p["export_method"],
        batch_size=int(p["batch_size"]),
        poll_seconds=float(p["poll_seconds"]),
        max_wait_polls=int(p["max_wait_polls"]),
    )
    return json.loads(json.dumps(result, allow_nan=False))


class _Model:
    def __init__(self, device, previous):
        self.device = device
        self.loaded = None
        self.expected = previous.get("checkpoint_sha256")
        if self.expected:
            configured = neural.expected_digest()
            if configured:
                self.check(configured)
            path = neural._checkpoint_path()
            if path.is_file():
                self.check(neural._sha256(path))

    def check(self, digest):
        if self.expected and self.expected.lower() != digest.lower():
            raise ValueError(
                "Checkpoint differs from this run. Choose another out_dir or resume=False."
            )

    def get(self):
        if self.loaded is None:
            self.loaded = pipeline.load_model(hardware(self.device))
        self.check(neural._sha256(self.loaded[2]))
        return self.loaded


def _process(record, progress, model, style, strict, predictor):
    cached = progress.cached(record) if not record.missing else None
    reject = progress.settings["quality"] == "strict" and record.flags
    if cached == "reuse" and not reject:
        progress.reuse(record)
        return
    if record.missing or reject:
        status = record.missing or "rejected_quality"
        reason = status.replace("_", " ") if record.missing else ", ".join(record.flags)
        with progress.db:
            progress.mark(record, status, "pairing" if record.missing else "quality", reason)
        if strict:
            raise ValueError(f"{record.requested} {reason}")
        return

    # If the process dies during an attempt, the old pointer still exists.
    # The coverage row prevents it being mistaken for a newly checked result.
    with progress.db:
        progress.mark(record, "pending", "processing")
    stage = "load"
    times = {}

    def timed(name, fn, *args, **kwargs):
        nonlocal stage
        stage = name
        t = perf_counter()
        result = fn(*args, **kwargs)
        times[name] = perf_counter() - t
        return result

    try:
        with TemporaryDirectory(dir=progress.directory / ".ssc") as scratch:
            staging = Path(scratch)
            info = None
            render = cached == "render"
            if render:
                index = open_catalog(progress.directory)
                groups = list(index.select(time=record.time)._groups(include_stale=True))
            else:
                obs = timed("read", record.load)
                loaded = None
                if predictor is None and any(h.is_numbered for h in obs.harps):
                    loaded = timed("model", model.get)
                groups, info = timed(
                    "segmentation",
                    pipeline._contour_one,
                    obs,
                    loaded,
                    model.device,
                    True,
                    predictor=predictor,
                    regional=not progress.settings["full_disk"],
                    timings=times,
                )
                del obs
            catalog = Catalog(groups, strict=True)
            formats = progress.settings["formats"]
            if not render:
                for g in groups:
                    g._retain_grid = "fits" in formats
                timed("measure", catalog.measure)
            products = timed(
                "products",
                io.write_products,
                catalog,
                staging,
                formats,
                style,
                progress.settings["full_disk"],
            )
            if progress.settings["extrapolation"]:
                from .atmosphere import compute

                products.extend(
                    timed(
                        "potential_field",
                        compute,
                        catalog,
                        progress.settings["extrapolation"],
                        staging,
                    )
                )
            stage = "commit"
            progress.commit(record, catalog, info, staging, products, times, render)
            log.info("%s committed %s regions", record.time, len(catalog))
    except Exception as exc:
        # Preserve detailed exceptions locally. Avoid leaking paths, credentials
        # or signed URLs into the portable run record.
        with progress.db:
            progress.mark(record, "failed", stage, f"{type(exc).__name__} during {stage}")
        if strict or stage in ("commit", "model") or isinstance(exc, (OSError, MemoryError)):
            raise
        log.warning("Failed at %s during %s", record.time, stage, exc_info=True)


def run_streaming(*, _predictor=None, _cases=None, **p):
    directory = destination(p["out_dir"], p["resume"])
    cfg = settings(p)
    if _predictor:
        cfg["source"] = "synthetic"
        if _cases:
            cfg["synthetic_cases"] = list(_cases)
    opts = {
        k: p[k]
        for k in (
            "cadence",
            "email",
            "data_dir",
            "poll_seconds",
            "max_wait_polls",
            "export_method",
            "batch_size",
            "local",
        )
    }
    from tqdm.auto import tqdm

    from .planning import count

    total = count(p["start"], p["end"], p["cadence"])
    enabled = p.get("progress")
    with (
        session(directory, cfg, p["resume"]) as progress,
        tqdm(
            total=total,
            unit="slot",
            desc="SSC observations",
            disable=None if enabled is None else not enabled,
            bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed} elapsed, ETA {remaining}]",
        ) as bar,
    ):

        def preflight():
            from .configuration import settings as user_settings

            if user_settings()["offline"]:
                raise RuntimeError(
                    "Offline mode prevents JSOC downloads. Use local=True or configure offline=False."
                )
            if not (p["email"] or os.getenv("JSOC_EMAIL")):
                raise ValueError("Set JSOC_EMAIL to a registered JSOC address")
            model.get()

        exhausted = False
        try:
            model = _Model(p["device"], progress.model)
            for record in records(
                progress.db,
                p["start"],
                p["end"],
                60 * p["harp_tolerance_minutes"],
                preflight=preflight,
                **opts,
            ):
                processed = progress.processed
                _process(
                    record, progress, model, p["style"] or PlotStyle(), p["strict"], _predictor
                )
                if progress.processed != processed:
                    gc.collect()
                bar.update(1)
            exhausted = True
        finally:
            gaps = progress.finish(exhausted)
        if gaps:
            warnings.warn(
                f"{gaps} incomplete slot(s). Inspect catalog.failure_table() before reuse.",
                RuntimeWarning,
                stacklevel=3,
            )
    return open_catalog(directory)
