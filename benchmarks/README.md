# SSC benchmarking

This directory contains a supplementary real-HMI read/preparation workload.
The packaged catalogue benchmark is invoked with `python -m ssc.benchmarking`
after installing `sheffield-solar-catalog[benchmark]`. No separate repository
or custom profiler is needed.

See the [Performance guide](https://gyengen.github.io/SheffieldSolarCatalog/performance/)
for reference results, reproducible commands, interpretation, report formats and
limitations. Benchmarks are opt-in and do not impose performance pass/fail limits.
