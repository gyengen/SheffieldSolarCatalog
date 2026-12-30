"""Read-only estimates and shared validation for downloads and runs."""

from __future__ import annotations

import inspect
import json
import math
import os
import re
import shutil
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from numbers import Integral, Real
from pathlib import Path
from types import MappingProxyType

from . import fetch, io, neural
from .configuration import RUN_KEYS, preferences, resolve
from .configuration import settings as user_settings
from .params import PlotStyle


def positive(value, name, *, integer=False, zero=False):
    if (
        isinstance(value, bool)
        or not isinstance(value, Integral if integer else Real)
        or not math.isfinite(value)
        or value < 0
        or (value == 0 and not zero)
    ):
        raise ValueError(
            f"{name} must be a {'non-negative' if zero else 'positive'} "
            f"{'integer' if integer else 'finite number'}"
        )


def sampling(start, end, cadence, poll_seconds=10, max_wait_polls=60, harp_tolerance_minutes=12):
    positive(cadence, "cadence", integer=True)
    positive(poll_seconds, "poll_seconds")
    positive(max_wait_polls, "max_wait_polls", integer=True)
    positive(harp_tolerance_minutes, "harp_tolerance_minutes", zero=True)
    t0 = fetch.to_datetime(start)
    t1 = fetch.to_datetime(end) if end is not None else None
    if t0.microsecond or (t1 and t1.microsecond):
        raise ValueError("JSOC requests require whole seconds")
    if t1 is not None and (t1 <= t0 or (t1 - t0).total_seconds() % 60):
        raise ValueError("end must follow start by a whole number of minutes")
    return t0, t1


def count(start, end, cadence):
    return 1 if end is None else math.ceil((end - start).total_seconds() / (60 * cadence))


def validate_style(style):
    if not isinstance(style, PlotStyle):
        raise TypeError("style must be a PlotStyle")
    import sunpy.visualization.colormaps  # noqa: F401  register HMI colour maps
    from matplotlib import colormaps, colors

    for key, value in vars(style).items():
        if key.endswith("figsize"):
            if not isinstance(value, (tuple, list)) or len(value) != 2:
                raise ValueError(f"{key} needs a width and height")
            for size in value:
                positive(size, key)
        elif key.endswith("dpi"):
            positive(value, key, integer=True)
        elif key.endswith("spacing"):
            positive(value, key)
        elif key.endswith("color") and not colors.is_color_like(value):
            raise ValueError(f"invalid {key}")
        elif key.endswith("cmap") and value not in colormaps:
            raise ValueError(f"unknown {key}")
    if type(style.watermark) is not bool:
        raise TypeError("watermark must be a boolean")


def ancestor(path, write=True):
    base = path
    while not base.exists():
        base = base.parent
    if not base.is_dir() or not os.access(base, os.X_OK | (os.W_OK if write else os.R_OK)):
        raise ValueError(f"directory is inaccessible or not writable at {base}")
    return base


def validate(options):
    p = dict(options)
    if p["progress"] is not None and type(p["progress"]) is not bool:
        raise TypeError("progress must be True, False or None")
    p["start"], p["end"] = sampling(
        *(
            p[k]
            for k in (
                "start",
                "end",
                "cadence",
                "poll_seconds",
                "max_wait_polls",
                "harp_tolerance_minutes",
            )
        )
    )
    for k in ("streaming", "resume", "strict", "full_disk", "local"):
        if type(p[k]) is not bool:
            raise TypeError(f"{k} must be a boolean")
    if p["local"] and not p["streaming"]:
        raise ValueError("local runs use streaming. For eager local data use ssc.load().")
    if not re.fullmatch(r"auto|cpu|cuda(?::[0-9]+)?", str(p["device"])):
        raise ValueError("device must be auto, cpu, cuda or cuda:N")
    p["device"] = str(p["device"])
    if p["quality"] not in ("flag", "strict"):
        raise ValueError("quality must be 'flag' or 'strict'")
    if not p["streaming"] and p["quality"] != "flag":
        raise ValueError("strict quality screening requires streaming")
    fetch.validate_export_method(p["export_method"])
    positive(p["batch_size"], "batch_size", integer=True)
    from .analysis import output_columns
    from .potential import config

    model_config = config(p["extrapolation"])
    if model_config and not p["streaming"]:
        raise ValueError("Use streaming or call catalog.extrapolate() on the in-memory result")
    if model_config and model_config.device.startswith("cuda"):
        hardware(model_config.device)
    output_columns(p["columns"])
    if type(p["include_regions"]) is not bool:
        raise TypeError("include_regions must be boolean")
    p["formats"] = io.normalize_formats(p["formats"])
    if p["style"] is not None or set(p["formats"]) & io.FIGURE_FORMATS:
        validate_style(PlotStyle() if p["style"] is None else p["style"])
    for key in ("data_dir", "out_dir"):
        if not p[key]:
            raise ValueError(f"{key} must be a directory")
        p[key] = Path(p[key]).expanduser().resolve()
        ancestor(p[key], write=key == "out_dir" or not p["local"])
    return p


def new_settings(p):
    from dataclasses import asdict

    from .potential import config

    cfg = config(p["extrapolation"])
    return asdict(cfg) if cfg else None


def hardware(device):
    if not re.fullmatch(r"auto|cpu|cuda(?::[0-9]+)?", str(device)):
        raise ValueError("Invalid PyTorch device")
    import torch

    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if device.startswith("cuda"):
        idx = (
            int(device.split(":")[1])
            if ":" in device
            else torch.cuda.current_device()
            if torch.cuda.is_available()
            else 0
        )
        if not torch.cuda.is_available() or idx >= torch.cuda.device_count():
            raise RuntimeError(f"requested {device} is unavailable")
        return f"cuda:{idx}"
    return "cpu"


@preferences("device")
def check_environment(device="auto"):
    """Local checks only. Never expose the email, checkpoint URL or tokens."""
    blockers = []
    try:
        resolved = hardware(device)
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        resolved = None
        blockers.append(
            "Install SSC with the nn extra"
            if isinstance(exc, ImportError)
            else "Requested PyTorch device unavailable"
        )
    path = neural._checkpoint_path()
    url = os.getenv("SSC_UNET_MODEL_URL", neural.DEFAULT_CHECKPOINT_URL)
    checkpoint = "local" if path.is_file() else "download required"
    digest = neural.expected_digest()
    if digest and not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
        blockers.append("SSC_UNET_MODEL_SHA256 must contain 64 hexadecimal characters")
    if path.is_file():
        if not path.stat().st_size or (digest and digest.lower() != neural._sha256(path)):
            blockers.append("Empty checkpoint or SHA-256 mismatch")
    elif user_settings()["offline"]:
        blockers.append("Offline mode requires a local U-Net checkpoint")
    elif "REPLACE_WITH" in url or not url.startswith("https://") or "example.com" in url:
        checkpoint = "unconfigured"
        blockers.append("Set SSC_UNET_CHECKPOINT or SSC_UNET_MODEL_URL")
    return dict(
        device=resolved,
        checkpoint=checkpoint,
        pinned=bool(digest and re.fullmatch(r"[a-fA-F0-9]{64}", digest)),
        blockers=blockers,
    )


@dataclass(frozen=True)
class Plan:
    _options: MappingProxyType = field(repr=False)

    _synthetic: tuple = ()
    _checkpoint: str | None = None

    def save_config(self, path):
        from .publication import recipe, save_json
        from .streaming import settings

        if not self._options["streaming"]:
            raise ValueError("Portable plans require streaming")
        cfg = settings(self._options)
        if self._synthetic:
            cfg["source"] = "synthetic"
            cfg["synthetic_cases"] = list(self._synthetic)
        return save_json(path, recipe(cfg, checkpoint=self._checkpoint))

    def summary(self, *, seconds_per_slot=None, benchmark=None):
        """Estimate storage and processing time using a measured pilot when available."""
        from .provenance import method

        p = self._options
        n = count(p["start"], p["end"], p["cadence"])
        model = check_environment(p["device"])
        index = p["out_dir"] / ".ssc/index.sqlite"
        existing = 0
        state = "new"
        if index.is_file() and p["resume"] and p["streaming"]:
            try:
                with closing(sqlite3.connect(index.as_uri() + "?mode=ro", uri=True)) as db:
                    old = json.loads(db.execute("SELECT settings FROM run").fetchone()[0])
                    from .progress import resume_diff
                    from .streaming import settings

                    new = settings(p)
                    changes, _ = resume_diff(old, new, resume=p["resume"])
                    if changes:
                        state = "incompatible"
                        model["blockers"].append("Resume settings differ in " + ", ".join(changes))
                    else:
                        existing = db.execute(
                            "SELECT COUNT(*) FROM coverage WHERE status IN "
                            "('detections','no_spots','no_numbered_harp')"
                        ).fetchone()[0]
                        state = "resume"
            except (sqlite3.Error, TypeError):
                state = "unreadable"
                model["blockers"].append("Inspect saved index or use a new out_dir")
        if existing == n:
            model["blockers"].clear()
        if not p["local"] and user_settings()["offline"] and existing < n:
            model["blockers"].append("Offline mode prevents new JSOC downloads")
        if not p["local"] and not (p["email"] or os.getenv("JSOC_EMAIL")) and existing < n:
            model["blockers"].append("Set JSOC_EMAIL for new downloads")
        if p["local"] and not p["data_dir"].is_dir():
            model["blockers"].append("Local data directory missing")
        per_image = sum({"png": 0.5, "pdf": 1, "fits": 6}.get(k, 0) for k in p["formats"])
        pending = max(0, n - existing)
        if self._synthetic:
            model = dict(device="cpu", checkpoint="synthetic", pinned=False, blockers=[])
        if self._checkpoint:
            configured = neural.expected_digest().lower()
            if configured != self._checkpoint:
                model["blockers"].append(
                    "Set SSC_UNET_MODEL_SHA256 to the archived checkpoint digest"
                )
        basis = "Supply seconds_per_slot to estimate time"
        if benchmark is not None:
            if seconds_per_slot is not None:
                raise ValueError("Choose either benchmark or seconds_per_slot")
            b = json.loads(Path(benchmark).read_text(encoding="utf-8"))
            workload = (
                "synthetic"
                if self._synthetic
                else "local HMI"
                if p["local"]
                else "JSOC including transfer"
            )
            if (
                not isinstance(b, dict)
                or b.get("workload") != workload
                or sorted(b.get("formats", [])) != sorted(p["formats"])
                or not b.get("verification", {}).get("ok")
                or not isinstance(b.get("summary"), dict)
                or b["summary"].get("gaps") != 0
                or not b.get("wall_seconds")
                or not b["summary"].get("slots")
            ):
                raise ValueError(
                    "Use a verified, complete benchmark for the same source and formats"
                )
            positive(b["wall_seconds"], "benchmark wall time")
            positive(b["summary"]["slots"], "benchmark slots", integer=True)
            seconds_per_slot = b["wall_seconds"] / b["summary"]["slots"]
            basis = "Measured benchmark wall time per requested slot. Match hardware and science settings."
        elif seconds_per_slot is not None:
            basis = "User-supplied wall seconds per slot"
        if seconds_per_slot is not None:
            positive(seconds_per_slot, "seconds_per_slot")
        elif existing and pending:
            with closing(sqlite3.connect(index.as_uri() + "?mode=ro", uri=True)) as db:
                samples = [
                    sum(
                        v
                        for k, v in json.loads(row[0]).items()
                        if k not in ("inference", "prepare_and_align")
                    )
                    for row in db.execute(
                        "SELECT timings FROM observations ORDER BY time DESC LIMIT 24"
                    )
                ]
            if samples and sum(samples) > 0:
                seconds_per_slot = sum(samples) / len(samples)
                basis = "Mean recorded stages for up to 24 previous observations. Excludes acquisition and final export."
        return dict(
            start_utc=p["start"].isoformat(),
            end_exclusive_utc=p["end"].isoformat() if p["end"] else None,
            cadence_minutes=p["cadence"],
            slots=n,
            estimated_remaining_seconds=0
            if not pending
            else round(seconds_per_slot * pending, 2)
            if seconds_per_slot is not None
            else None,
            timing_basis=basis,
            timing_slots=pending,
            storage_exclusions="HTML, optional field cubes and model summaries are additional",
            existing=state,
            reusable_before_verification=existing,
            fresh_exports=0
            if p["local"]
            else 3 * (math.ceil(n / p["batch_size"]) if p["streaming"] else 1),
            estimated_new_raw_MiB=0 if p["local"] else 130 * pending,
            estimated_new_output_MiB=round(
                pending * (0.25 + 10 * per_image + 10 * bool(p["full_disk"])), 2
            ),
            assumptions="130 MiB raw per slot, five regions x two images, 0.25 MiB tables and labels, 10 MiB extra for full disk. Retries vary.",
            free_output_MiB=shutil.disk_usage(ancestor(p["out_dir"])).free // 2**20,
            free_raw_MiB=shutil.disk_usage(ancestor(p["data_dir"], not p["local"])).free // 2**20,
            formats=list(p["formats"]),
            columns=p["columns"],
            extrapolation=new_settings(p),
            include_regions=p["include_regions"],
            method=method(),
            **model,
        )

    def run(self):
        from .pipeline import run

        if self._synthetic:
            from .example import _run_example

            p = self._options
            return _run_example(
                p["out_dir"],
                cases=self._synthetic,
                formats=p["formats"],
                resume=False,
                style=p["style"],
                columns=p["columns"],
                include_regions=p["include_regions"],
                extrapolation=p["extrapolation"],
                progress=p["progress"],
            )
        if self._checkpoint and neural.expected_digest().lower() != self._checkpoint:
            raise ValueError(
                "Set SSC_UNET_MODEL_SHA256 to the archived checkpoint digest before replay"
            )
        return run(**self._options)


def plan(start, end=None, **kwargs):
    """Validate a request without creating files, downloading or running inference."""
    from .pipeline import run

    args = inspect.signature(run).bind(start, end, **kwargs)
    resolve(args.arguments, RUN_KEYS)
    args.apply_defaults()
    return Plan(MappingProxyType(validate(args.arguments)))
