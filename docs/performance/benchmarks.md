# 2. Controlled benchmarks

These repeatable baselines measure SSC's pipeline stages on a small synthetic fixture and on real HMI file loading/preparation. They provide **consistent timing references** with downloadable JSON and CSV provenance files—not estimates of full multi-year processing time.

## Reference machine *(used for both baselines below)*

| Property | Configuration |
| --- | --- |
| Processor | AMD EPYC 9V74 (9 logical CPUs available, affinity 0–8) |
| Memory | 9.73 GiB RAM (no GPU) |
| System | Virtualised x86-64 Linux (kernel 6.18.64), Python 3.12.16 |
| Software | SSC `0.4.0.dev2` · NumPy 2.3.5 · SciPy 1.17.0 · SunPy 8.0.2 · Astropy 8.0.3 · PyTorch 2.16.0+cpu |

*This is a shared virtual machine, so exclusive CPU scheduling is not guaranteed. Each run used 4 numerical-library threads.*

## Baseline A — controlled synthetic workflow

Exercises the full streaming, geometry, K-means, measurement, potential-field, and CSV/SQLite export pipeline using a tiny **96 × 96 synthetic FITS fixture** (one spot per frame) and a fixed mask instead of U-Net inference. **Do not extrapolate these times to 4096 × 4096 HMI images**—see [1. Full-resolution HMI timing (CPU)](real-hmi.md) for that.

Each workload ran a warm-up followed by 3 measured rounds into a fresh output directory:

| Observations | Median time (s) | Spread / IQR (s) | Min–max (s) | Per obs (s) | Median output (bytes) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.880 | 0.121 | 0.875–1.037 | 0.880 | 222,452 |
| 5 | 5.149 | 1.313 | 4.750–6.501 | 1.030 | 552,414 |
| 10 | 10.222 | 0.934 | 9.831–11.076 | 1.022 | 933,129 |

Process-lifetime peak memory across the whole suite was **~0.485 GiB** (including Python and its libraries, not per observation).

Median accumulated stage times (seconds; timers overlap where nested):

| Observations | Read | Prepare/align | Segmentation *(includes prepare)* | Measure | Potential field |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.016 | 0.066 | 0.072 | 0.167 | 0.230 |
| 5 | 0.097 | 0.309 | 0.342 | 1.132 | 1.461 |
| 10 | 0.179 | 0.620 | 0.702 | 1.758 | 2.773 |

**Downloads:** [HTML report](../assets/performance/0.4.0.dev2/synthetic/report.html) · [JSON provenance](../assets/performance/0.4.0.dev2/synthetic/results.json) · [CSV measurements](../assets/performance/0.4.0.dev2/synthetic/measurements.csv)

## Baseline B — real HMI file loading and preparation

Uses a staged local HMI observation at **2012-01-06 01:00:00 TAI (`00:59:26 UTC`)**: one 4096 × 4096 continuum image, one magnetogram, and 20 HARP bitmaps (22 FITS files, 34.95 MB). It stops before radial conversion, U-Net inference, and catalogue measurement.

Each workload ran 1 warm-up followed by 3 measured rounds (4 threads, potentially warm OS file cache):

| Workload | Median time (s) | Spread / IQR (s) | Min–max (s) |
| --- | ---: | ---: | ---: |
| Read matched FITS files | 0.858 | 0.183 | 0.820–1.064 |
| Read, prepare continuum & magnetogram, verify alignment | 16.159 | 0.976 | 15.693–16.994 |

Process-lifetime peak memory across both workloads and warm-ups was **~1.37 GiB**.

**Downloads:** [JSON provenance & checksums](../assets/performance/0.4.0.dev2/hmi-preprocessing/results.json) · [CSV measurements](../assets/performance/0.4.0.dev2/hmi-preprocessing/measurements.csv)

To repeat Baseline B locally with the same staged files:

```bash
SSC_BENCHMARK_DATA=/path/to/single-hmi-slot \
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 \
python -m pytest benchmarks/hmi_preprocessing.py \
  --benchmark-only --benchmark-save-data --benchmark-json=hmi-preprocessing.json
```

---

**See also:** [1. Full-resolution HMI timing (CPU)](real-hmi.md) · [3. Estimate runtime and profile](profiling.md)
