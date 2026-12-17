"""User preferences. Scientific recipes and catalogue metadata are separate."""

import inspect
import json
import os
import re
import tempfile
from functools import wraps
from pathlib import Path

from platformdirs import user_config_path

DEFAULTS = dict(
    email=None,
    device="auto",
    working_dir=".",
    data_dir="ssc_data",
    out_dir="ssc_output",
    model_dir="~/.cache/sheffield-solar-catalog",
    formats=["csv", "png"],
    columns="basic",
    progress=True,
    resume=True,
    offline=False,
    verbose=False,
)
ENV = {"email": "JSOC_EMAIL", "model_dir": "SSC_MODEL_CACHE_DIR", "device": "SSC_DEVICE"}
PATHS = ("working_dir", "data_dir", "out_dir", "model_dir")


def _path():
    return Path(
        os.getenv("SSC_CONFIG_FILE") or user_config_path("ssc", appauthor=False) / "config.json"
    ).expanduser()


def _validate(values):
    from .analysis import output_columns
    from .io import normalize_formats

    extra = values.keys() - DEFAULTS.keys()
    if extra:
        raise ValueError(f"Unknown preferences: {sorted(extra)}")
    for key, value in values.items():
        if isinstance(DEFAULTS[key], bool) and type(value) is not bool:
            raise TypeError(f"{key} must be a boolean")
        if key in PATHS:
            if not isinstance(value, (str, os.PathLike)) or not str(value).strip():
                raise ValueError(f"Choose a directory for {key}")
            path = Path(value).expanduser()
            values[key] = str(path.resolve() if key == "working_dir" else path)
        if key == "email" and (
            not isinstance(value, str) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value)
        ):
            raise ValueError("Supply a valid JSOC email address")
        if key == "device" and not re.fullmatch(r"auto|cpu|cuda(?::[0-9]+)?", str(value)):
            raise ValueError("device must be auto, cpu, cuda or cuda:N")
        if key == "formats":
            values[key] = list(normalize_formats(value))
            if not values[key]:
                raise ValueError("Choose at least one format")
        if key == "columns":
            output_columns(value)
    return values


def _read():
    try:
        values = json.loads(_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(values, dict):
        raise ValueError("Expected an SSC preferences object. Use ssc.configure(reset=True).")
    return _validate(values)


def settings(saved=None):
    """Effective private settings. Never serialise this result in a report."""
    values = dict(DEFAULTS, formats=list(DEFAULTS["formats"])) | (
        _read() if saved is None else saved
    )
    values.update({k: os.environ[v] for k, v in ENV.items() if os.getenv(v)})
    root = Path(values["working_dir"]).expanduser().resolve()
    values["working_dir"] = str(root)
    for k in PATHS[1:]:
        values[k] = str(root / Path(values[k]).expanduser())
    return values


def configure(*, reset=False, **changes):
    """Inspect masked preferences, save supplied keys, or reset only the preferences file.

    Use None to remove a single override. JSOC_EMAIL, SSC_DEVICE and
    SSC_MODEL_CACHE_DIR take precedence over saved preferences.
    """
    if type(reset) is not bool or (reset and changes):
        raise ValueError("Use reset=True alone")
    path = _path()
    if reset:
        path.unlink(missing_ok=True)
    if changes:
        saved = _read()
        for key, value in changes.items():
            if key not in DEFAULTS:
                raise ValueError(f"Unknown preference: {key}")
            if value is None:
                saved.pop(key, None)
            else:
                saved[key] = value
        _validate(saved)
        for key in PATHS:
            if Path(settings(saved)[key]).is_file():
                raise ValueError(f"{key} points to a file")
        payload = json.dumps(saved, indent=2)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with tempfile.NamedTemporaryFile(
            dir=path.parent, delete=False, mode="w", encoding="utf-8"
        ) as f:
            tmp = Path(f.name)
            try:
                f.write(payload)
                f.close()
                os.replace(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)
    visible = settings()
    if visible["email"]:
        visible["email"] = "*** (configured)"
    return visible


def resolve(options, keys):
    config = settings()
    if config["verbose"]:
        from . import enable_logging

        enable_logging()
    for key in keys:
        options.setdefault(key, False if key == "local" else config[key])
    if "local" in keys and config["offline"]:
        options["local"] = True
    return options


def preferences(*keys):
    """Apply preferences only for omitted arguments, including positional paths."""

    def decorate(fn):
        signature = inspect.signature(fn)

        @wraps(fn)
        def call(*args, **kwargs):
            bound = signature.bind(*args, **kwargs)
            resolve(bound.arguments, keys)
            return fn(*bound.args, **bound.kwargs)

        return call

    return decorate


RUN_KEYS = (
    "email",
    "data_dir",
    "out_dir",
    "device",
    "formats",
    "columns",
    "progress",
    "resume",
    "local",
)
