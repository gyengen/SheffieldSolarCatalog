"""A thin command line over the Python API. Use environment variables or local preferences."""

import argparse
import json
import sqlite3

from . import (
    __version__,
    check_environment,
    cite,
    describe,
    download_model,
    example,
    load_config,
    open_catalog,
    plan,
)
from .params import PlotStyle


def resume(
    out_dir,
    *,
    strict=False,
    export_method=None,
    batch_size=None,
    poll_seconds=None,
    max_wait_polls=None,
):
    """Reconstruct a saved streaming request, including the original source mode."""
    from .configuration import settings
    from .potential import PotentialField

    index = open_catalog(out_dir)
    with index._connect() as db:
        cfg = json.loads(db.execute("SELECT settings FROM run").fetchone()[0])
    if cfg["source"] == "JSOC" and settings()["offline"]:
        raise RuntimeError(
            "Offline mode is enabled; disable it with ssc.configure(offline=False) "
            "to resume a JSOC run, or relink local FITS files."
        )
    style = PlotStyle(**cfg["style"]) if cfg["style"] else None
    p = plan(
        cfg["start_utc"],
        cfg["end_utc"],
        cadence=cfg["cadence"],
        device=cfg["device"],
        data_dir=cfg["data_dir"],
        out_dir=out_dir,
        formats=cfg["formats"],
        extrapolation=PotentialField(**cfg["extrapolation"]) if cfg.get("extrapolation") else False,
        columns=cfg.get("columns", "basic"),
        include_regions=cfg.get("include_regions", True),
        style=style,
        quality=cfg["quality"],
        harp_tolerance_minutes=cfg["harp_tolerance_minutes"],
        full_disk=cfg["full_disk"],
        export_method=cfg.get("export_method", "url") if export_method is None else export_method,
        batch_size=cfg.get("batch_size", 24) if batch_size is None else batch_size,
        poll_seconds=cfg.get("poll_seconds", 10) if poll_seconds is None else poll_seconds,
        max_wait_polls=cfg.get("max_wait_polls", 60) if max_wait_polls is None else max_wait_polls,
        local=cfg["source"] != "JSOC",
        resume=True,
        strict=strict,
    )
    if cfg["source"] == "synthetic":
        from .example import _predict
        from .streaming import run_streaming

        return run_streaming(**p._options, _predictor=_predict, _cases=cfg.get("synthetic_cases"))
    return p.run()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ssc", description="Sheffield Solar Catalog")
    parser.add_argument("-V", "--version", action="version", version=f"ssc {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    doctor = commands.add_parser("doctor")
    doctor.add_argument("--device", default=argparse.SUPPRESS)
    commands.add_parser("download-model", help="Download and verify the U-Net segmentation weights")
    check = commands.add_parser(
        "self-test", help="Verify this installation and write an HTML report"
    )
    check.add_argument("--offline", action=argparse.BooleanOptionalAction, default=None)
    check.add_argument(
        "--refresh",
        action="store_true",
        help="Request a fresh JSOC slot instead of using verified cached files",
    )
    check.add_argument("--suite", default="all")
    check.add_argument("--out-dir")
    check.add_argument("--data-dir")
    check.add_argument("--verbose", action="store_true", default=None)
    check.add_argument("--open-report", action="store_true")
    commands.add_parser("describe").add_argument("field", nargs="?")
    commands.add_parser("cite").add_argument("--bibtex", action="store_true")
    commands.add_parser("methods").add_argument("out_dir")
    replay = commands.add_parser("replay")
    replay.add_argument("path")
    replay.add_argument("--out-dir", default="ssc_replay")
    replay.add_argument("--data-dir", default="ssc_data")
    for name in ("plan", "run"):
        child = commands.add_parser(name, argument_default=argparse.SUPPRESS)
        if name == "plan":
            child.add_argument("--save-config")
            child.add_argument("--seconds-per-slot", type=float)
        child.add_argument("--progress", action=argparse.BooleanOptionalAction)
        child.add_argument("start")
        child.add_argument("end", nargs="?", default=None)
        child.add_argument("--cadence", type=int)
        child.add_argument("--device")
        child.add_argument("--data-dir")
        child.add_argument("--out-dir")
        child.add_argument("--formats", nargs="+")
        child.add_argument("--extrapolation", action="store_true")
        child.add_argument(
            "--columns",
            help="Preset name or comma-separated fields",
            type=lambda x: (
                x
                if x in {"basic", "all", "quality", "magnetic", "morphology"}
                else [f.strip() for f in x.split(",")]
            ),
        )
        child.add_argument("--no-regions", dest="include_regions", action="store_false")
        child.add_argument("--quality", choices=("flag", "strict"))
        child.add_argument("--export-method", choices=("url", "url-tar"))
        child.add_argument("--batch-size", type=int)
        for flag in ("local", "full-disk", "strict"):
            child.add_argument("--" + flag, action="store_true")
        child.add_argument("--fresh", dest="resume", action="store_false")
    for name in ("resume", "inspect", "verify", "example"):
        child = commands.add_parser(name)
        child.add_argument("out_dir")
        if name == "resume":
            child.add_argument("--strict", action="store_true")
            child.add_argument("--export-method", choices=("url", "url-tar"), default=None)
            child.add_argument("--batch-size", type=int, default=None)
        if name == "verify":
            child.add_argument("--products-only", action="store_true")
    opts = vars(parser.parse_args(argv))
    name = opts.pop("command")
    try:
        if name == "self-test":
            from . import self_test

            return self_test(**opts).exit_code
        if name == "cite":
            print(cite("bibtex" if opts["bibtex"] else "text"))
            return 0
        if name == "download-model":
            print(download_model())
            return 0
        if name == "methods":
            print(open_catalog(opts["out_dir"]).methods())
            return 0
        if name == "describe":
            result = describe(opts["field"])
        elif name == "doctor":
            from .provenance import environment

            diagnostics = check_environment(**opts)
            result = dict(version=__version__, environment=environment(), **diagnostics)
        elif name == "plan":
            path = opts.pop("save_config", None)
            rate = opts.pop("seconds_per_slot", None)
            request = plan(**opts)
            result = request.summary(seconds_per_slot=rate)
            if path:
                request.save_config(path)
        elif name == "verify":
            result = open_catalog(opts["out_dir"]).verify(raw=not opts["products_only"])
        else:
            if name == "replay":
                catalog = load_config(**opts).run()
            elif name == "inspect":
                catalog = open_catalog(**opts)
            elif name == "resume":
                catalog = resume(**opts)
            elif name == "example":
                catalog = example(**opts)
            else:
                catalog = plan(**opts).run()
            result = catalog.summary()
            result["out_dir"] = str(catalog.out_dir)
    except (ValueError, TypeError, OSError, RuntimeError, ImportError, sqlite3.Error) as exc:
        parser.error(str(exc))
    if isinstance(result, str):
        print(result)
        return 0
    print(json.dumps(result, indent=2))
    return int(bool(result.get("gaps") or result.get("errors") or result.get("blockers")))


if __name__ == "__main__":
    raise SystemExit(main())
