# 1. Full-resolution HMI timing (CPU)

This page summarises a completed **24-observation CPU run** on real 4096 × 4096 SDO/HMI data (`2023-07-01 00:00–04:48 UTC`, 12-minute cadence). All 24 observations finished with zero gaps, zero NaNs in area or flux, and passed `cat.verify()`.

## Run setup

| Setting | Value |
| --- | --- |
| Processor | 8-core Intel Xeon Platinum 8358 (CPU-only, `16 GiB` RAM) |
| SSC version | `0.4.1` (`export_method="url-tar"`, `batch_size=24`) |
| Output | Zstd Parquet (`columns="all"`, active-region summaries, no field modelling) |
| Scene activity | 240 regions · 1,090 whole spots · 979 umbrae · 5,146 measurement rows |

## Time per observation

Total elapsed time was **1,837.3 s** (**76.6 s per observation**), of which **~60.8 s** was local compute and **~15.7 s** was JSOC download and overhead.

| Step | 24 obs (s) | Per obs (s) | Share of wall time |
| --- | ---: | ---: | ---: |
| Read FITS files (`read`) | 18.5 | 0.8 | 1.0% |
| Load model (`model`) | 0.1 | < 0.1 | < 0.1% |
| **Segmentation (`segmentation`)** | **1,336.7** | **55.7** | **72.8%** |
| ↳ *Prepare & align (inside segmentation)* | *204.0* | *8.5* | *11.1%* |
| ↳ *U-Net inference, CPU FP32 (inside segmentation)* | *1,115.9* | *46.5* | *60.7%* |
| Measure & summarise (`measure`) | 104.8 | 4.4 | 5.7% |
| Write products (`products`) | 0.0 | 0.0 | 0.0% |
| **Compute subtotal** *(non-nested)* | **1,460.1** | **60.8** | **79.5%** |
| JSOC download & overhead *(remainder)* | 377.2 | 15.7 | 20.5% |

*The two indented steps run inside `segmentation`: do not add them on top of the subtotal. The remaining `16.8 s` (`0.7 s/obs`) inside `segmentation` covers post-inference HARP bitmap alignment, submap extraction, connected-component labelling, and K-means umbral splitting (`ssc/pipeline.py`).*

**Main takeaway:** On CPU, the neural network alone takes about **46.5 seconds per image** (roughly **three-quarters of compute time**), regardless of how many sunspots are on the disc. During long multi-year runs directly from JSOC, however, remote download limits can still set the overall pace (see [5. JSOC bulk export limits and polling reliability](../issues/jsoc-export-limits.md)).

## Disk space (24 active-Sun observations)

| Item | Total | Per observation | Notes |
| --- | ---: | ---: | --- |
| Temporary raw FITS (`raw/`) | 770.6 MiB | **32.1 MiB** | Safe to delete once verified |
| Feature table (`catalog.parquet`) | 1.2 MiB | **51.2 KiB** | 69 columns, Zstd compressed |
| Group summary (`regions.parquet`) | 11 KiB | ~0.5 KiB | 11 columns |
| Run index & metadata (`.ssc/`) | 5.8 MiB | ~247 KiB | Resumability and provenance |

*Expect smaller Parquet outputs during quiet solar-minimum periods and slightly larger outputs during major solar-maximum groups.*

## Honest caveats

- **Single run only:** This was one operational run, not a repeated multi-round benchmark; there is no spread (IQR) reported, and no checked-in JSON provenance file for it (unlike the [controlled baselines](benchmarks.md)).
- **Not yet measured:** Peak memory (RAM) and GPU (CUDA) speed are not recorded here.
- **Earlier interrupted attempt:** An earlier warm-up on `2012-01-06 00:59:26 UTC` in a smaller virtualised environment was stopped after ~5 minutes without finishing a frame; that earlier attempt produced no usable timing numbers.

---

**Next:** [2. Controlled benchmarks](benchmarks.md) · [3. Estimate runtime and profile](profiling.md) · [8. Running on HPC and Slurm](../guide/hpc.md)
