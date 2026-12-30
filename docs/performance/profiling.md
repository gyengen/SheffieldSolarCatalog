# 3. Estimate runtime and profile

Use your own measured rate from a short representative sample before launching a long study.

## Estimate runtime for a time series

Run a small test window first, check its seconds per observation (from `report.html`, or from `catalog_metadata.json` summing top-level stages and skipping nested `prepare_and_align` / `inference`), then pass that rate to `summary(seconds_per_slot=...)`:

```python
import ssc

request = ssc.plan(
    start="2023-07-01 11:59:23",
    end="2023-07-03 11:59:23",
    cadence=60,
    out_dir="study-run",
)
preview = request.summary(seconds_per_slot=18)  # illustrative placeholder; use your measured rate
print("Slots:", preview["slots"], "Estimated seconds:", preview["estimated_remaining_seconds"])
```

From the command line, pass `--seconds-per-slot 18` to `ssc plan` (replacing `18` with your own measured rate, for example `~61 s` compute or `~77 s` wall time in the 8-core CPU run in [1. Full-resolution HMI timing (CPU)](real-hmi.md)). When resuming an existing directory, `request.summary()` automatically estimates the rate from up to 24 completed observations.

## Run the built-in benchmark tool

Install the optional dependencies:

```bash
python -m pip install "sheffield-solar-catalog[benchmark]"
```

Synthetic offline benchmark:

```bash
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 \
python -m ssc.benchmarking --out-dir synthetic-benchmark --rounds 3 --sizes 1 5 10 --extrapolation
```

Use `--activity quiet` or `--activity crowded` to test different spot densities.

Real local HMI benchmark (requires staged FITS files, the `nn` extra, and `ssc download-model`; excludes JSOC downloading):

```bash
python -m ssc.benchmarking \
  --out-dir hmi-benchmark \
  --data-dir path/to/local-fits \
  --start "2012-01-06 00:59:26" \
  --cadence 60 --sizes 1 --rounds 5 --device cpu --extrapolation
```

Set `--device cuda` to test GPU inference on a CUDA-capable machine. Reports written to `--out-dir` include `report.html`, `results.json`, `measurements.csv`, and `pytest-benchmark.json` (inspect/redact local paths before sharing the raw pytest file).

*(Peak RSS on Linux/macOS reflects the whole process lifetime, including warm-ups. Use a separate process per workload for cleaner memory measurements.)*

## Profile a custom workflow

Use standard Python profiling tools separately from reference timing (profiling adds overhead):

```bash
python -m cProfile -o ssc-cpu.prof my_research_workflow.py
python -m pstats ssc-cpu.prof

python -m pip install memray
python -m memray run -o ssc-memory.bin my_research_workflow.py
python -m memray flamegraph ssc-memory.bin
```

[Memray](https://bloomberg.github.io/memray/) is optional on Linux/macOS; [PyTorch Profiler](https://docs.pytorch.org/docs/stable/profiler.html) can inspect tensor operations and GPU memory.

## Simple ways to run faster

- **Use a GPU when available:** Set `device="cuda"` (or `"auto"`) to speed up full-disc U-Net inference on local or low-wait GPU setups.
- **Keep `full_disk=False` (default):** Converts only numbered active-region cutouts to radial magnetic field instead of the full 4096 × 4096 magnetogram.
- **Choose compact outputs:** Prefer `"parquet"`, `"csv"`, or `"sqlite"` over per-region `"png"`, `"pdf"`, or `"fits"` exports unless you actually need the images.
- **Set thread limits on shared machines:** Control `OMP_NUM_THREADS` / `OPENBLAS_NUM_THREADS`, and call `ssc.clear_model_cache()` when releasing PyTorch memory between workloads.

---

**See also:** [Overview](index.md) · [1. Full-resolution HMI timing (CPU)](real-hmi.md) · [2. Controlled benchmarks](benchmarks.md) · [8. Running on HPC and Slurm](../guide/hpc.md)
