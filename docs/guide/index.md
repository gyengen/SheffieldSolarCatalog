# Research workflow

Move from a single test observation to a complete scientific workflow: set up your personal defaults, plan and run a multi-observation time series, inspect and export results, recover interrupted jobs, and reproduce your study.

## Before you begin

Complete [Getting started](../start/index.md) so you have an active `ssc` Conda environment, the cached U-Net weights, and a registered JSOC email (or your own local HMI FITS files).

## The scientific workflow

| Step | Goal | What you will learn |
| --- | --- | --- |
| [**1. Typical setup**](setup.md) | Set personal defaults and common run options. | Save defaults with `ssc.configure()`, review typical formats and presets, and link to the full references. |
| [**2. Plan and run a time series**](workflow.md) | Generate a multi-observation catalogue. | Define UTC time windows and cadences, preview storage and blockers with `ssc.plan()`, and run `request.run()`. |
| [**3. Inspect, analyse, and export**](analyse.md) | Turn catalogues into scientific results. | Check coverage and integrity, extract spot/umbra/region tables, plot evolution, and export filtered reports. |
| [**4. Long runs and recovery**](../STREAMING.md) | Keep large runs safe and resumable. | Resume interrupted jobs, handle failed slots, relink moved FITS files, and clean up temporary attempts. |
| [**5. Reproduce and share**](../REPRODUCIBILITY.md) | Archive and replay an exact study. | Inspect provenance files, replay a completed run, and save portable recipes. |
| [**6. Example workflow**](../gallery/01_catalogue.ipynb) | Run a complete worked notebook. | See rendered tables, continuum and magnetogram plots, magnetic data, potential-field extrapolation, and replay in one notebook. |

[Start with Step 1: Typical setup →](setup.md)
