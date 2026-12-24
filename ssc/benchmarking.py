"""Optional, informational SSC benchmark reporting using pytest-benchmark."""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from importlib.metadata import version
from pathlib import Path


def environment():
    """Capture comparable hardware and runtime resource descriptors, not host identity."""
    import psutil
    from cpuinfo import get_cpu_info

    process = psutil.Process()
    affinity = process.cpu_affinity() if hasattr(process, "cpu_affinity") else None
    limits = {}
    for name in ("cpu.max", "memory.max", "cpuset.cpus.effective"):
        path = Path("/sys/fs/cgroup") / name
        if path.is_file():
            limits[name] = path.read_text().strip()
    packages = {}
    for name in (
        "sheffield-solar-catalog",
        "numpy",
        "scipy",
        "astropy",
        "sunpy",
        "scikit-image",
        "pandas",
        "pytest-benchmark",
        "psutil",
        "torch",
    ):
        try:
            packages[name] = version(name)
        except Exception:
            packages[name] = None
    torch = sys.modules.get("torch")
    return dict(
        cpu=get_cpu_info().get("brand_raw", platform.processor()),
        logical_cpus=psutil.cpu_count(),
        affinity=affinity,
        ram_bytes=psutil.virtual_memory().total,
        architecture=platform.machine(),
        os=platform.system(),
        kernel=platform.release(),
        python=platform.python_version(),
        packages=packages,
        limits=limits,
        threads={
            key: os.getenv(key)
            for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
        },
        cuda_devices=(
            [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
            if torch is not None
            else None
        ),
    )


def snapshot():
    import psutil

    return dict(
        environment=environment(),
        available_ram_bytes=psutil.virtual_memory().available,
        load_average=list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
    )


def write_report(directory, results, exit_code):
    """Export portable measurements and use pandas' existing HTML/CSV renderers."""
    import pandas as pd

    runs = []
    summary = []
    for item in results.get("benchmarks", []):
        stats = item["stats"]
        extra = item["extra_info"]
        samples = stats.get("data", [])
        trials = extra["trials"]
        if len(samples) != len(trials):
            raise ValueError("Timing and environment records do not match")
        for seconds, trial in zip(samples, trials, strict=True):
            runs.append(dict(workload=item["name"], seconds=seconds, **trial))
        consistent = all(t["before"]["environment"] == t["after"]["environment"] for t in trials)
        consistent = consistent and all(
            t["before"]["environment"] == trials[0]["before"]["environment"] for t in trials
        )
        summary.append(
            dict(
                workload=item["name"],
                observations=extra["observations"],
                rounds=len(samples),
                median_seconds=stats["median"],
                iqr_seconds=stats["iqr"],
                min_seconds=stats["min"],
                max_seconds=stats["max"],
                environment_consistent=consistent,
            )
        )
    report = dict(schema_version=1, exit_code=int(exit_code), summary=summary, runs=runs)
    (directory / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    rows = []
    for run in runs:
        basic = {
            key: run[key]
            for key in ("workload", "round", "seconds", "output_bytes", "peak_process_rss_bytes")
        }
        for stage, seconds in run["stages"].items():
            basic[f"{stage}_seconds"] = seconds
        rows.append(basic)
    pd.DataFrame(rows).to_csv(directory / "measurements.csv", index=False)
    first = runs[0]["before"]["environment"] if runs else {}
    env_table = pd.DataFrame(list(first.items()), columns=["Property", "Value"])
    summary_table = pd.DataFrame(summary)
    detail_table = pd.DataFrame(rows)
    html = (
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>SSC performance</title>'
        "<style>body{font:16px system-ui;margin:2rem;color:#182632}table{border-collapse:collapse;"
        "font-size:.9rem}th,td{border:1px solid #ccc;padding:.4rem;text-align:left}"
        "section{overflow-x:auto;margin-bottom:2rem}th{background:#e8eef2}</style>"
        "<h1>SSC computational performance</h1>"
        f"<p>Benchmark execution exit code: {int(exit_code)}. Informational, not a performance test.</p>"
        "<p>Wall times include SSC streaming and export; stage timings may be nested. "
        "Peak RSS is a process-lifetime high-water mark, not a per-trial allocation measurement. "
        "CUDA allocations are not measured. See JSON for per-trial hardware, input and model provenance.</p>"
        "<h2>Reference environment (first trial)</h2><section>"
        + env_table.to_html(index=False)
        + "</section><h2>Runtime distributions</h2><section>"
        + summary_table.to_html(index=False)
        + "</section><h2>Measured trials</h2><section>"
        + detail_table.to_html(index=False)
        + "</section></html>"
    )
    (directory / "report.html").write_text(html, encoding="utf-8")
    return report


def main(argv=None):
    """Run packaged benchmark workloads explicitly; normal SSC tests do not run them."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--sizes", nargs="+", type=int, default=[1])
    parser.add_argument("--activity", choices=("quiet", "standard", "crowded"), default="standard")
    parser.add_argument(
        "--data-dir", type=Path, help="Local HMI FITS root; omit for synthetic input"
    )
    parser.add_argument("--start", help="UTC time of first real observation")
    parser.add_argument("--cadence", type=int, default=60, help="Real observations: minutes")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--extrapolation", action="store_true")
    args = parser.parse_args(argv)
    if args.rounds < 2 or any(n < 1 for n in args.sizes) or args.cadence < 1:
        parser.error("Use at least two rounds, positive sizes and positive cadence")
    if bool(args.data_dir) != bool(args.start):
        parser.error("--data-dir and --start must be supplied together")
    if args.data_dir and not args.data_dir.is_dir():
        parser.error("--data-dir must exist")
    if args.device == "cuda" and not args.data_dir:
        parser.error("Synthetic example does not exercise CUDA")
    try:
        import psutil  # noqa: F401
        import pytest
        import pytest_benchmark  # noqa: F401
    except ImportError:
        parser.error("Install the optional SSC benchmark extra first")
    args.out_dir = args.out_dir.resolve()
    args.out_dir.mkdir(parents=True, exist_ok=False)
    raw = args.out_dir / "pytest-benchmark.json"

    class WorkloadPlugin:
        @pytest.fixture
        def ssc_benchmark_config(self):
            return args

        def pytest_generate_tests(self, metafunc):
            if "size" in metafunc.fixturenames:
                metafunc.parametrize("size", args.sizes)

    code = pytest.main(
        [
            str(Path(__file__).with_name("_benchmark_workloads.py")),
            "-q",
            "--benchmark-only",
            "--benchmark-json",
            str(raw),
            "--benchmark-save-data",
            "-o",
            "addopts=",
            "-o",
            "testpaths=",
        ],
        plugins=[WorkloadPlugin()],
    )
    if raw.exists():
        write_report(args.out_dir, json.loads(raw.read_text()), code)
    return int(code)


if __name__ == "__main__":
    raise SystemExit(main())
