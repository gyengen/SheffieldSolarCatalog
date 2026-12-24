"""Optional real-HMI read and alignment benchmark; one complete local FITS slot."""

import os
from pathlib import Path

import pytest

from ssc import Observation, __version__
from ssc._benchmark_workloads import peak_rss
from ssc.alignment import verify_pair
from ssc.benchmarking import snapshot
from ssc.preprocess import prepare_map
from ssc.provenance import digest, source_digest


@pytest.mark.parametrize("align", [False, True], ids=["read", "read-and-prepare"])
def test_hmi_preprocessing(benchmark, align):
    root = Path(os.environ["SSC_BENCHMARK_DATA"])
    continuum = sorted(root.rglob("*.continuum.fits"))
    magnetic = sorted(root.rglob("*.magnetogram.fits"))
    patches = sorted(root.rglob("*.bitmap.fits"))
    if len(continuum) != 1 or len(magnetic) != 1 or not patches:
        pytest.fail("Stage exactly one matched HMI continuum, magnetogram and its HARP bitmaps")
    paths = [*continuum, *magnetic, *patches]
    inputs = [dict(file=p.name, bytes=p.stat().st_size, sha256=digest(p)) for p in paths]
    trials = []
    before = None

    def setup():
        nonlocal before
        before = snapshot()

    def workload():
        obs = Observation.from_files(continuum[0], magnetic[0], patches)
        if align:
            c = prepare_map(obs.continuum, "continuum")
            m = prepare_map(obs.magnetogram, "magnetogram", radial=False)
            verify_pair(c, m)
            return c.data.shape, m.data.shape
        return len(obs.harps)

    def teardown():
        trials.append(
            dict(
                round=len(trials),
                before=before,
                after=snapshot(),
                stages={},
                output_bytes=0,
                peak_process_rss_bytes=peak_rss(),
                inputs=inputs,
                settings=dict(
                    version=__version__,
                    source_sha256=source_digest(),
                    source="real_hmi",
                    workload="read-and-prepare" if align else "read",
                ),
                model=None,
            )
        )

    result = benchmark.pedantic(workload, setup=setup, teardown=teardown, rounds=3, warmup_rounds=1)
    if align:
        assert result == ((4096, 4096), (4096, 4096))
    else:
        assert result == len(patches)
    benchmark.extra_info.update(observations=1, trials=trials[1:], source="real_hmi")
