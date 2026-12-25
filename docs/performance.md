# Performance

SSC publishes computational reference measurements to help researchers estimate time and resources and to enable repeatable profiling. These are **informational baselines**, not scientific accuracy checks, hardware requirements or performance pass/fail tests. Timing results vary with hardware, allocation, software, workload, cache state and the selected output formats.

## Reference CPU environment

| Property | Measured configuration |
| --- | --- |
| Processor | AMD EPYC 9V74, 9 logical CPUs available (affinity 0–8) |
| RAM | 9.73 GiB (no GPU exposed) |
| Platform | Virtualised x86-64 Linux, kernel 6.18.64 |
| Python | 3.12.16 |
| SSC | 0.4.0.dev2 |
| Dependencies | NumPy 2.3.5, SciPy 1.17.0, SunPy 8.0.2, Astropy 8.0.3, PyTorch 2.16.0+cpu, pytest-benchmark 5.3.1, psutil 7.2.2 |

The environment is shared/virtualised; exclusive CPU time and host scheduling are not guaranteed. Hardware, dependency, affinity and accessible cgroup limits are recorded before and after each trial. Available memory and load averages are retained where available. Hardware descriptors agreed throughout the synthetic run; this does not prove equal host load.

## Baseline A — controlled offline workflow

SSC's existing 96 × 96 synthetic FITS fixture (one standard spot per observation) exercises the actual streaming, geometry, K-means, physical measurements, potential-field and export pipeline. The fixture supplies a threshold mask instead of U-Net inference; these results **must not be extrapolated to full-resolution HMI**. Input preparation and a warm-up are excluded. Each of three measured rounds uses a new output directory, all catalogue columns, CSV/SQLite, and potential-field modelling (default basic profiles). Numerical library thread settings were four.

| Observations | Median wall time (s) | IQR (s) | Min–max (s) | Median s/observation | Median output (bytes) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.880 | 0.121 | 0.875–1.037 | 0.880 | 222,452 |
| 5 | 5.149 | 1.313 | 4.750–6.501 | 1.030 | 552,414 |
| 10 | 10.222 | 0.934 | 9.831–11.076 | 1.022 | 933,129 |

Observed median processing time per observation is similar across the 5- and 10-observation workloads. The small sample and restricted synthetic input do not establish large-scale performance. The process-lifetime peak resident memory across the suite was approximately 0.485 GiB, including Python and its dependencies; it is **not** per-observation memory.

Median accumulated component timings (seconds):

| Observations | Read | Prepare/align | Segmentation (includes prepare and fixture inference) | Measure | Potential field |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.016 | 0.066 | 0.072 | 0.167 | 0.230 |
| 5 | 0.097 | 0.309 | 0.342 | 1.132 | 1.461 |
| 10 | 0.179 | 0.620 | 0.702 | 1.758 | 2.773 |

These existing per-stage timers are nested in places and do not account for all streaming overhead (for example publication, database commits and garbage collection). Do not sum them as an exclusive pie chart.

**Recorded results:** [HTML report](assets/performance/0.4.0.dev2/synthetic/report.html) · [JSON with all trial provenance](assets/performance/0.4.0.dev2/synthetic/results.json) · [CSV stage measurements](assets/performance/0.4.0.dev2/synthetic/measurements.csv).

## Baseline B — real full-resolution HMI load and preparation

A local archive of the HMI observation at **2012-01-06 01:00:00 TAI (00:59:26 UTC)** contains one 4096 × 4096 continuum image, one magnetogram and twenty HARP bitmaps (22 FITS files, 34,951,680 bytes). Each workload was warmed once, followed by three measured rounds with four numerical-library threads. The read-and-prepare workload includes FITS reading, continuum preprocessing, LOS magnetogram preparation and pair verification. It does not include radial conversion, segmentation or catalogue generation.

| Workload | Median wall time (s) | IQR (s) | Min–max (s) |
| --- | ---: | ---: | ---: |
| Read matched FITS files | 0.858 | 0.183 | 0.820–1.064 |
| Read, prepare continuum and magnetogram, verify pair | 16.159 | 0.976 | 15.693–16.994 |

Both workloads completed all measured rounds; the recorded hardware descriptors were consistent throughout, and CPU, affinity, RAM, OS kernel and dependency versions matched Baseline A. CUDA devices were not queried because this preprocessing workload does not import PyTorch. The process-lifetime peak RSS was approximately 1.37 GiB, including warm-ups and both workloads. Files were read from potentially warm OS caches; these measurements are not cold-storage throughput.

**Recorded results:** [JSON with timing samples, input digests and hardware snapshots](assets/performance/0.4.0.dev2/hmi-preprocessing/results.json) · [CSV trial measurements](assets/performance/0.4.0.dev2/hmi-preprocessing/measurements.csv).

To repeat this component benchmark, clone the SSC repository, install the benchmark extra, and stage the same FITS slot (the JSON lists exact filenames and SHA-256 digests). Run from the repository root:

```bash
SSC_BENCHMARK_DATA=/path/to/single-hmi-slot OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 python -m pytest benchmarks/hmi_preprocessing.py --benchmark-only --benchmark-save-data --benchmark-json=hmi-preprocessing.json
```

The standard pytest-benchmark output gives the timing distributions; the native JSON includes machine-specific metadata and the recorded environmental snapshots. The published portable JSON removes unnecessary machine identity metadata.

## Full-resolution inference status

A complete 4096 × 4096 HMI observation at 2012-01-06 01:00:00 TAI (00:59:26 UTC) and the released, verified U-Net checkpoint were staged locally. The CPU full-pipeline warm-up with eight numerical-library threads was interrupted after approximately five minutes without a completed observation. There are **no valid wall-time or memory measurements for the complete real-HMI pipeline** from that attempt. This is a feasibility limitation of the reference session, not a U-Net accuracy assessment. No peak-memory, throughput or scaling claims are made from the interrupted run.

## Reproduce the benchmarks

Install the optional tools in the existing SSC environment:

```bash
python -m pip install "sheffield-solar-catalog[benchmark] @ git+https://github.com/gyengen/SheffieldSolarCatalog.git@master"
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 python -m ssc.benchmarking --out-dir synthetic-benchmark --rounds 3 --sizes 1 5 10 --extrapolation
```

The example shows the shell syntax on Linux/macOS. On Windows set the corresponding environment variables in your shell before execution. Use a fresh output directory. Set `--activity quiet` or `--activity crowded` to investigate synthetic complexity separately. The packaged benchmark suite is intentionally not collected by normal pytest or SSC verification.

To benchmark real HMI data, stage the continuum, magnetogram and HARP FITS files in the local layout documented in [Configuration](CONFIGURATION.md), install the `nn` extra and run `ssc download-model` first. The runner refuses to start real-data inference without the local checkpoint; the benchmark does not include JSOC downloading.

```bash
python -m ssc.benchmarking --out-dir hmi-benchmark --data-dir path/to/local-fits --start "2012-01-06 00:59:26" --cadence 60 --sizes 1 --rounds 5 --device cpu --extrapolation
```

Specify a start time that is present in your staged data (UTC) and use only sizes/cadences for which you have complete matched observations. Every measured trial uses an empty output directory; the model is loaded and the cache warmed before timing. File-system cache is not forcibly flushed. `--device` selects neural inference; the optional potential-field modelling uses its default automatic device selection. To profile GPU inference, select `--device cuda` on a suitable installation.

The runner uses [pytest-benchmark](https://pytest-benchmark.readthedocs.io/) for statistics and [psutil](https://psutil.readthedocs.io/) for resource metadata; SSC reuses its own existing streaming timers. Reports include:

- `report.html`: summary tables, measured rounds, and reference environment.
- `results.json`: full timing samples, input checksums, model metadata, settings, per-stage totals and hardware snapshots.
- `measurements.csv`: one row per trial, with stage times and storage.
- `pytest-benchmark.json`: native local benchmark output (may include machine identifiers or paths; inspect/redact before sharing).

Peak RSS on Linux/macOS is a process-lifetime high-water mark including earlier workloads and warm-up, not a resettable per-trial peak or GPU allocation. Unsupported OS values are blank. Use a separate process per workload for a cleaner peak-memory measurement.

## Profile a particular research workflow

Use established profiling software instead of a new SSC profiler. Profile separately from reference timing, since instrumentation adds overhead:

```bash
python -m cProfile -o ssc-cpu.prof my_research_workflow.py
python -m pstats ssc-cpu.prof
python -m pip install memray
python -m memray run -o ssc-memory.bin my_research_workflow.py
python -m memray flamegraph ssc-memory.bin
```

[Memray](https://bloomberg.github.io/memray/) is optional on supported Linux/macOS platforms. [PyTorch Profiler](https://docs.pytorch.org/docs/stable/profiler.html) can investigate tensor operations and GPU memory. Neither is required for catalogue generation.

## Estimating runtime for a study today

Processing time depends on active-region count, spot complexity, compute device (CPU vs. CUDA), optional potential-field modelling, and figure exports. For a long time series, run a short representative sample first, measure its elapsed wall time per slot (from `report.html`, or from `catalog_metadata.json` `observations[].seconds` by summing top-level stages and excluding nested `prepare_and_align` and `inference` sub-timers inside `segmentation`), and pass that rate into `summary(seconds_per_slot=...)`:

```python
import ssc

request = ssc.plan(
    start="2023-07-01 11:59:23",
    end="2023-07-03 11:59:23",
    cadence=60,
    out_dir="study-run",
)
# Estimate total runtime using a measured rate (for example, 18 seconds per slot)
preview = request.summary(seconds_per_slot=18)
print("Slots:", preview["slots"], "Estimated seconds:", preview["estimated_remaining_seconds"])
```

From the command line, pass `--seconds-per-slot 18` to `ssc plan`. When resuming an existing run directory, `request.summary()` automatically estimates the rate from up to 24 previously completed observations.

## Practical levers for faster runs

- **GPU inference:** Set `device="cuda"` (or `"auto"` on a CUDA-enabled PyTorch install) to accelerate 16-tile full-disc U-Net inference.
- **Regional magnetogram conversion:** Keep `full_disk=False` (the default) so radial field conversion runs only on numbered HARP cutouts rather than the entire 4096 × 4096 magnetogram.
- **Lighter output formats:** For large multi-day runs, prefer `"csv"`, `"parquet"`, or `"sqlite"` over per-region `"png"`, `"pdf"`, and `"fits"` exports unless images are needed.
- **Memory & thread control:** Use `OMP_NUM_THREADS` / `OPENBLAS_NUM_THREADS` on shared HPC nodes, and call `ssc.clear_model_cache()` to release in-memory PyTorch model references when switching workloads.

Verification suite durations include setup and assertions and are not estimates of research throughput. Full multi-activity real-HMI scaling, controlled CPU-count comparisons, sustained runs and CPU/CUDA comparison require additional measurements; they are not established by the synthetic baseline.
