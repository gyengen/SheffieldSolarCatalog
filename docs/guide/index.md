# Research workflow

Move from a single test observation to a complete scientific workflow: set up your personal defaults, plan and run a multi-observation time series, inspect the segmentation, then analyse and export the measurements. The final steps explain recovery, reproducibility and a worked example.

## Before you begin

Complete [Getting started](../start/index.md) so you have an active `ssc` Conda environment, the cached U-Net weights, and a registered JSOC email (or your own local HMI FITS files). Prefer to see a complete offline run first? Jump straight to [7. Example workflow](../gallery/01_catalogue.ipynb).

## The scientific workflow

| Step | Goal | What you will learn |
| --- | --- | --- |
| [**1. Typical setup**](setup.md) | Set personal defaults and environment overrides. | Save reusable preferences with `ssc.configure()`, understand precedence rules, and configure shared machines via environment variables. |
| [**2. Plan and run a time series**](workflow.md) | Generate a multi-observation catalogue. | Define UTC time windows and cadences, preview storage and blockers with `ssc.plan()`, execute `request.run()`, and check coverage and integrity. |
| [**3. Inspect the segmentation**](segmentation.md) | Review the segmentation and its measurements before analysis. | Plot a selected observation, display its measurements, access images and labels, and iterate through frames for inspection videos. |
| [**4. Analyse and export**](analyse.md) | Turn catalogues into scientific results. | Discover parameters, calculate statistics, filter and sort measurements, plot distributions and evolution, train a simple machine-learning model, and export selected data. |
| [**5. Long runs and recovery**](../STREAMING.md) | Keep large runs safe and resumable. | Understand streaming vs. in-memory runs, resume interrupted jobs, handle failed slots, relink moved FITS files, and clean up temporary attempts. |
| [**6. Reproduce and share**](../REPRODUCIBILITY.md) | Archive and replay an exact study. | Inspect provenance files, replay a completed run (online or strictly offline), and save portable recipes. |
| [**7. Example workflow**](../gallery/01_catalogue.ipynb) | Run a complete worked notebook. | See coverage checks, rendered tables, continuum and magnetogram cutouts, and `run_config.json` replay in one offline notebook. |
| [**8. Running on HPC and Slurm**](hpc.md) | Scale multi-year runs on shared clusters. | Configure node-matched environments, choose chunk/`batch_size`/Parquet settings, coordinate JSOC exports across workers, monitor progress, and merge shards. |

[Start with Step 1: Typical setup →](setup.md)
