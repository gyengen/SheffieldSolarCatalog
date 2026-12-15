"""Measure an isolated fresh run. Report synthetic and model workloads separately."""

from __future__ import annotations

import json
import threading
from contextlib import nullcontext
from pathlib import Path
from time import perf_counter

import numpy as np


def benchmark(
    out_dir, *, observations=1, formats=("sqlite",), start=None, end=None, profile=False, **options
):
    """Use generated FITS without start, or time a genuine run with start/end."""
    import psutil

    from .example import _run_example
    from .pipeline import run
    from .planning import positive

    positive(observations, "observations", integer=True)
    path = Path(out_dir).expanduser().resolve()
    if path.exists() and any(path.iterdir()):
        raise ValueError("Benchmark in an empty out_dir for comparable results")
    work = "synthetic"
    cuda = False
    profiler = nullcontext()
    if start is None and (options or end is not None or profile):
        raise ValueError("Use start for model, profiling or acquisition options")
    if start is not None:
        import torch

        from .planning import hardware

        device = hardware(options.get("device", "auto"))
        cuda = device.startswith("cuda")
        if cuda:
            torch.cuda.synchronize(device)
            torch.cuda.reset_peak_memory_stats(device)
        if profile:
            profiler = torch.profiler.profile(record_shapes=True, profile_memory=True)
        work = "local HMI" if options.get("local") else "JSOC including transfer"
    process = psutil.Process()
    rss = [process.memory_info().rss]
    stop = threading.Event()

    def monitor():
        while not stop.wait(0.05):
            rss.append(process.memory_info().rss)

    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
    t = perf_counter()
    try:
        with profiler as trace:
            if start is None:
                cases = ["standard", "quiet", "crowded", "missing", "overlap", "unnumbered"]
                index = _run_example(
                    path, formats, True, None, [cases[i % len(cases)] for i in range(observations)]
                )
            else:
                index = run(start, end, out_dir=path, formats=formats, resume=False, **options)
            if cuda:
                torch.cuda.synchronize(device)
    finally:
        stop.set()
        thread.join()
    elapsed = perf_counter() - t
    if profile:
        trace.export_chrome_trace(str(path / "torch-trace.json"))
    with index._connect() as db:
        rows = [
            json.loads(row[0])
            for row in db.execute("SELECT timings FROM observations ORDER BY time")
        ]
    stages = {}
    for key in sorted(set().union(*(r.keys() for r in rows))):
        x = [r[key] for r in rows if key in r]
        stages[key] = dict(
            n=len(x),
            first=x[0],
            median=float(np.median(x)),
            p95=float(np.percentile(x, 95)),
            warm_median=float(np.median(x[1:])) if len(x) > 1 else None,
        )
    report = dict(
        workload=work,
        summary=index.summary(),
        wall_seconds=elapsed,
        committed_per_hour=3600 * len(rows) / elapsed,
        stages_seconds=stages,
        peak_rss_MiB=max(rss) / 2**20,
        end_rss_MiB=process.memory_info().rss / 2**20,
        gpu_peak_MiB=torch.cuda.max_memory_allocated(device) / 2**20 if cuda else None,
        output_bytes=sum(p.stat().st_size for p in index.iter_files()),
        verification=index.verify(),
        formats=list(formats) if not isinstance(formats, str) else [formats],
    )
    (path / "benchmark.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
