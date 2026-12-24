"""Workloads for the opt-in benchmark runner, never collected by ordinary tests."""

from __future__ import annotations

import json
import shutil
import sys
from datetime import timedelta

import ssc
from ssc.benchmarking import snapshot
from ssc.example import START, _fixture, _predict
from ssc.fetch import to_datetime
from ssc.neural import _checkpoint_path, clear_model_cache, load_model
from ssc.streaming import run_streaming


def peak_rss():
    try:
        import resource
    except ImportError:
        return None
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == "darwin" else value * 1024


def test_catalogue(benchmark, tmp_path, ssc_benchmark_config, size):
    config = ssc_benchmark_config
    synthetic = config.data_dir is None
    cadence = 60 if synthetic else config.cadence
    start = START if synthetic else to_datetime(config.start)
    data = tmp_path / "fits" if synthetic else config.data_dir.resolve()
    if synthetic:
        for i in range(size):
            _fixture(data, start + timedelta(minutes=i * cadence), case=config.activity)
    else:
        if not _checkpoint_path().is_file():
            raise RuntimeError("Stage model weights with ssc download-model before benchmarking")
        # Warm cache before measurement; verifies the checkpoint and imports torch.
        load_model(config.device)
    output = tmp_path / "catalogue"
    trials = []
    before = None

    def setup():
        nonlocal before
        # The warm-up and each measured trial get an empty destination.
        if output.exists():
            shutil.rmtree(output)
        before = snapshot()

    def target():
        options = dict(
            cadence=cadence,
            data_dir=data,
            out_dir=output,
            local=True,
            formats=("csv", "sqlite"),
            columns="all",
            strict=True,
            extrapolation=config.extrapolation,
            device=config.device,
            resume=False,
            progress=False,
        )
        end = start + timedelta(minutes=size * cadence)
        if synthetic:
            plan = ssc.plan(start, end, **options)
            return run_streaming(
                **plan._options, _predictor=_predict, _cases=[config.activity] * size
            )
        return ssc.run(start, end, **options)

    def teardown():
        after = snapshot()
        manifest = json.loads((output / "catalog_metadata.json").read_text())
        if manifest["gaps"] or manifest["processed"] != size:
            raise RuntimeError("Incomplete catalogue, not a valid timing sample")
        stages = {}
        for observation in manifest["observations"]:
            for name, seconds in observation["seconds"].items():
                stages[name] = stages.get(name, 0.0) + seconds
        trials.append(
            dict(
                round=len(trials),
                before=before,
                after=after,
                stages=stages,
                output_bytes=sum(f.stat().st_size for f in output.rglob("*") if f.is_file()),
                peak_process_rss_bytes=peak_rss(),
                detections=manifest["detections"],
                model=manifest["model"],
                settings=manifest["settings"],
                inputs=[
                    dict(time=o["time_utc"], inputs=o["inputs"], regions=o["regions"])
                    for o in manifest["observations"]
                ],
            )
        )

    try:
        benchmark.pedantic(
            target,
            setup=setup,
            teardown=teardown,
            rounds=config.rounds,
            warmup_rounds=1,
            iterations=1,
        )
        benchmark.extra_info.update(
            observations=size, trials=trials[1:], source="synthetic" if synthetic else "real_hmi"
        )
    finally:
        if not synthetic:
            clear_model_cache()
