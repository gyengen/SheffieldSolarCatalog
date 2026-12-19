# User guide

Move from a single test observation to a complete scientific workflow: plan and run multi-observation time series, customise outputs, analyse active regions, recover interrupted jobs, and reproduce your results.

## Before you begin

Complete [Getting started](../start/index.md) so you have an active `ssc` Conda environment, the cached U-Net weights, and a registered JSOC email (or your own local HMI FITS files).

## The scientific workflow

| Step | Goal | What you will learn |
| --- | --- | --- |
| [**1. Plan and run a time series**](workflow.md) | Generate a multi-observation catalogue. | Define UTC time windows and cadences, preview storage and blockers with `ssc.plan()`, and run a catalogue. |
| [**2. Configure preferences**](../CONFIGURATION.md) | Set persistent defaults and data paths. | Save or override your JSOC email, compute device, working directories, and local FITS layout. |
| [**3. Parameters and options**](../PARAMETERS.md) | Tailor what SSC measures and exports. | Choose column presets, output formats, quality screening, figure styles, and optional magnetic modelling. |
| [**4. Inspect, analyse, and export**](analyse.md) | Turn catalogues into scientific results. | Check coverage and integrity, extract spot/umbra/region tables, plot evolution, and export filtered reports. |
| [**5. Long runs and recovery**](../STREAMING.md) | Keep large runs safe and resumable. | Resume interrupted jobs, diagnose failed slots, relink moved FITS files, and clean up temporary attempts. |
| [**6. Reproduce and share**](../REPRODUCIBILITY.md) | Archive and replay an exact study. | Save portable run recipes, inspect provenance files, and compare results across environments. |

[Start with Step 1: Plan and run a time series →](workflow.md)
