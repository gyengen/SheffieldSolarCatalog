"""One-command verification for source trees and installed wheels."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import webbrowser
from pathlib import Path

from ..configuration import settings
from ..provenance import digest, environment, now, source_digest
from .report import Report

HERE = Path(__file__).parent
SUITES = json.loads((HERE / "metadata.json").read_text(encoding="utf-8"))


def _copy_inputs(work):
    root = HERE / "resources"
    if not root.is_dir():
        root = HERE.parents[1]
    for pattern in (
        "tests/*/test_*.py",
        "tests/build_hmi_fixture.py",
        "tests/data/*.json",
        "tests/data/*.npz",
        "benchmarks/hmi-20230701.json",
    ):
        for p in root.glob(pattern):
            target = work / p.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, target)
    (work / "pytest.ini").write_text(
        "[pytest]\npythonpath = tests\nmarkers =\n    external_hmi\n    cuda\n    torch\n",
        encoding="utf-8",
    )


def _execute(work, suites, mode, config, data, blocked):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("SSC_", "PYTEST_", "JSOC_"))}
    env.update(
        MPLBACKEND="Agg",
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
        SSC_CONFIG_FILE=str(work / "preferences.json"),
        PYTHONPATH=str(HERE.parents[1]),
        PYTHONDONTWRITEBYTECODE="1",
        OMP_NUM_THREADS="2",
        OPENBLAS_NUM_THREADS="2",
    )
    if mode == "online" and config["email"]:
        env["JSOC_EMAIL"] = config["email"]
    if data:
        env["SSC_TEST_DATA"] = str(data)
    if blocked:
        env["SSC_HMI_BLOCKED"] = str(blocked)
    output = work / "outcome.json"
    output.unlink(missing_ok=True)
    subprocess.run(
        [sys.executable, "-m", "ssc.verification.worker", mode, *suites],
        cwd=work,
        env=env,
        timeout=900 if mode == "online" else 1800,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    return json.loads(output.read_text(encoding="utf-8"))


def self_test(
    *, suite="all", out_dir=None, data_dir=None, offline=None, verbose=None, open_report=False
):
    """Run SSC checks and return a Report. By default JSOC acquisition runs first.

    Supply offline=True to suppress exports or data_dir for a single local HMI
    slot. Reports go into a new directory. No previous results are overwritten.
    """
    from .. import __version__

    if suite != "all" and suite not in SUITES:
        raise ValueError("Choose all or " + ", ".join(SUITES))
    config = settings()
    if offline is None:
        offline = config["offline"]
    if verbose is None:
        verbose = config["verbose"]
    if any(type(x) is not bool for x in (offline, verbose, open_report)):
        raise TypeError("offline, verbose and open_report must be booleans")
    chosen = list(SUITES) if suite == "all" else [suite]
    folder = (
        Path(out_dir or Path(config["working_dir"]) / "ssc_verification").expanduser().resolve()
    )
    folder.parent.mkdir(parents=True, exist_ok=True)
    try:
        folder.mkdir(mode=0o700)
    except FileExistsError:
        if not folder.is_dir():
            raise
        folder = Path(tempfile.mkdtemp(prefix="run-", dir=folder))
    data_dir = data_dir or os.getenv("SSC_TEST_DATA")
    data = Path(data_dir).expanduser().resolve() if data_dir else None
    mode = "local" if data else "offline" if offline or "acquisition" not in chosen else "online"
    started = time.monotonic()
    report = Report(
        folder,
        {s: SUITES[s] for s in chosen},
        dict(
            ssc=__version__,
            started=now(),
            source_sha256=source_digest(),
            mode=mode,
            requested_device=config["device"],
            **environment(),
        ),
    )
    report.environment.pop("threads", None)
    if mode == "online":
        print(
            "Checking JSOC access for the July 2023 reference export. Use offline=True to skip downloads.",
            flush=True,
        )
    print(f"SSC {__version__} verification ({mode})", flush=True)
    blocked = False
    try:
        with tempfile.TemporaryDirectory(prefix="ssc-check-") as temp:
            work = Path(temp)
            _copy_inputs(work)
            report.environment["fixtures"] = {
                p.relative_to(work).as_posix(): digest(p)
                for p in work.rglob("*")
                if p.suffix in (".npz", ".json", ".py")
            }
            for name in chosen:
                print(f"{SUITES[name]['title']} ...", flush=True)
                try:
                    result = _execute(
                        work,
                        [name],
                        mode if name == "acquisition" else "checks",
                        config,
                        data,
                        blocked,
                    )
                    report.add(name, result)
                    if verbose:
                        for item in result["rows"]:
                            print(item["nodeid"], item["status"], item["note"])
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    report.errors.append(
                        f"{name} worker did not finish ({type(exc).__name__}). Check the installation and available resources."
                    )
                if name == "acquisition" and mode != "offline":
                    valid = any(
                        r["nodeid"].endswith("[integrity]") and r["status"] == "passed"
                        for r in report.results
                    )
                    if not valid and report.environment.get("observed_utc") and mode == "online":
                        # Only the historical replay depends on byte identity.
                        data = work / "raw"
                        blocked = "archive"
                    elif not valid:
                        data = None
                        blocked = True
                    elif not data:
                        data = work / "raw"
                print(report.line(name), flush=True)
                for row in report.results:
                    if row["suite"] == name and row["status"] == "failed":
                        print(row["note"], flush=True)
    except KeyboardInterrupt:
        report.errors.append("Verification interrupted by the user.")
    except OSError as exc:
        report.errors.append(
            f"Could not stage verification resources ({type(exc).__name__}). Reinstall SSC."
        )
    report.duration = time.monotonic() - started
    report.write()
    for error in report.errors:
        print(error)
    print(report.status.upper(), report.line(), report.html_path, sep="\n")
    if open_report:
        webbrowser.open(report.html_path.as_uri())
    return report
