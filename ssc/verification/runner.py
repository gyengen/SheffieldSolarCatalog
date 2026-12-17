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
from .acquisition import cached_slot, publish_cache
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
    if "environment" in suites:
        env["SSC_DEVICE"] = config["device"]
        env["SSC_MODEL_CACHE_DIR"] = config["model_dir"]
        env["SSC_VERIFY_DIRS"] = json.dumps(
            {k: config[k] for k in ("working_dir", "data_dir", "out_dir")}
        )
        for key in ("SSC_UNET_CHECKPOINT", "SSC_UNET_MODEL_SHA256"):
            if os.getenv(key):
                env[key] = (
                    str(Path(os.environ[key]).expanduser().resolve())
                    if key.endswith("CHECKPOINT")
                    else os.environ[key]
                )
    if mode == "online" and config["email"]:
        env["JSOC_EMAIL"] = config["email"]
    if data:
        env["SSC_TEST_DATA"] = str(data)
    if blocked:
        env["SSC_HMI_BLOCKED"] = str(blocked)
    output = work / "outcome.json"
    output.unlink(missing_ok=True)
    current = work / "active.txt"
    started = time.monotonic()
    last = started
    previous = ""
    limit = 900 if mode == "online" else 1800
    with subprocess.Popen(
        [sys.executable, "-m", "ssc.verification.worker", mode, *suites],
        cwd=work,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as child:
        try:
            while child.poll() is None:
                stamp = time.monotonic()
                if stamp - started > limit:
                    raise subprocess.TimeoutExpired("verification", limit)
                if current.exists():
                    active = current.read_text(encoding="utf-8").strip()
                    if active and active != previous and (mode == "online" or config["verbose"]):
                        print("  " + active.split("::")[-1], flush=True)
                        previous = active
                    if stamp - last >= 15:
                        n = sum(1 for _ in work.rglob("*.fits"))
                        files = f", {n} FITS files received" if mode == "online" else ""
                        print(f"  {int(stamp - started)} s elapsed{files}", flush=True)
                        last = stamp
                time.sleep(0.25)
        finally:
            if child.poll() is None:
                child.kill()
        if child.returncode:
            raise subprocess.CalledProcessError(child.returncode, "verification")
    return json.loads(output.read_text(encoding="utf-8"))


def self_test(
    *,
    suite="all",
    out_dir=None,
    data_dir=None,
    offline=None,
    verbose=None,
    open_report=False,
    refresh=False,
):
    """Run SSC checks and return a Report. By default JSOC acquisition runs first.

    Set refresh=True to replace the current cache after a successful reference comparison.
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
    if any(type(x) is not bool for x in (offline, verbose, open_report, refresh)):
        raise TypeError("offline, verbose, refresh and open_report must be booleans")
    chosen = list(SUITES) if suite == "all" else [suite]
    config["verbose"] = verbose
    if suite in ("segmentation", "magnetic_modelling") and str(config["device"]).startswith("cuda"):
        chosen.insert(0, "environment")
    data_dir = data_dir or os.getenv("SSC_TEST_DATA")
    if refresh and (offline or data_dir or "acquisition" not in chosen):
        raise ValueError("refresh requires online acquisition without local test data")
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
    data = Path(data_dir).expanduser().resolve() if data_dir else None
    mode = "local" if data else "offline" if offline or "acquisition" not in chosen else "online"
    cache = Path(config["working_dir"]) / "ssc_verification" / "reference"
    if mode == "online" and not refresh:
        data = cached_slot(cache)
        if data:
            mode = "cached"
            print("Using cached FITS. Use refresh=True to repeat live JSOC checks.")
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
                for f in ("active.txt", "completed.jsonl"):
                    (work / f).unlink(missing_ok=True)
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

                except (OSError, ValueError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
                    report.recover(name, work / "completed.jsonl")
                    if isinstance(exc, KeyboardInterrupt):
                        raise
                    report.errors.append(
                        f"{name} worker did not finish ({type(exc).__name__}). Check the installation and available resources."
                    )
                if name == "acquisition" and mode != "offline":
                    valid = any(
                        r["nodeid"].endswith("[integrity]") and r["status"] == "passed"
                        for r in report.results
                    )
                    if not valid:
                        data = None
                        blocked = True
                    else:
                        scientific = any(
                            r["nodeid"].endswith("[science]") and r["status"] == "passed"
                            for r in report.results
                        )
                        if report.environment.get("archive_matches") not in (19, None):
                            blocked = "archive"
                        if mode == "online":
                            data = work / "raw"
                            if scientific:
                                try:
                                    publish_cache(data, cache)
                                    report.environment["cache"] = "saved"
                                except (OSError, ValueError):
                                    report.environment["cache"] = "write failed"
                                    print(
                                        "Could not save the verified cache. Continuing with temporary files."
                                    )
                        if blocked == "archive":
                            print(
                                "Archive bytes differ. Review the scientific comparison. Exact replay skipped."
                            )
                report.account(name)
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
    for name in chosen:
        report.account(name)
    report.duration = time.monotonic() - started
    report.write()
    for error in report.errors:
        print(error)
    print(report.status.upper(), report.line(), report.html_path, sep="\n")
    if open_report:
        webbrowser.open(report.html_path.as_uri())
    return report
