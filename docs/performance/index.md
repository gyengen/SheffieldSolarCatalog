# Performance

These pages give realistic timing and storage numbers so you can plan your own SSC runs. They are **practical reference points**, not hardware requirements or accuracy checks. Your exact speed will depend on your computer, whether data are already downloaded, active-region count, and chosen output formats.

## At a glance *(real full-resolution HMI, 8 CPU cores)*

| Question | Rough number | Notes |
| --- | --- | --- |
| Processing time per observation | **~61 s** | Mostly the neural network (~46.5 s on CPU); see [1. Full-resolution HMI timing](real-hmi.md). |
| With JSOC download included | **~77 s** | For a single 24-slot batch; long runs are limited by JSOC queue rules. |
| Temporary raw images | **~32 MiB** / obs | Safe to delete after each chunk passes verification. |
| Saved Parquet catalogue | **~51 KiB** / obs | Compact Zstd Parquet (all 69 columns, active-Sun example). |

## What is still unmeasured

- **Peak memory (RAM)** for a full-resolution run.
- **GPU (CUDA) speedups**: no completed GPU benchmark is published yet.
- **Repeated multi-round variance** and **quiet- vs active-Sun scaling** on full-resolution HMI.

## Performance guide

| Page | What it covers |
| --- | --- |
| [**1. Full-resolution HMI timing (CPU)**](real-hmi.md) | Real 24-observation timing and disk-space breakdown on 4096 × 4096 SDO/HMI data. |
| [**2. Controlled benchmarks**](benchmarks.md) | Repeatable small-scale synthetic workflow and single-frame HMI load/prepare baselines, with downloadable results. |
| [**3. Estimate runtime and profile**](profiling.md) | How to estimate study runtimes, repeat benchmarks, profile bottlenecks, and speed up runs. |
