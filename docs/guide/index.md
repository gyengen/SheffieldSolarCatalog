# Conduct a research workflow

This tutorial investigates the evolution of sunspot area and unsigned magnetic flux in NOAA 13354 over a short sequence of SDO/HMI observations. The same workflow can be adapted to other active regions, dates and measurements.

Complete [installation](../start/index.md) and [model preparation](../MODEL_RELEASE.md) first. Run the Python blocks below in order in the same session, or combine them into a script named `research_workflow.py` in your workspace.

## 1. Configure SSC

For remote observations, register your email with JSOC and configure it as described in [Configuration](../CONFIGURATION.md). On a private computer you can save it interactively:

```python
import ssc

ssc.configure(email=input("Registered JSOC email: ").strip())
print(ssc.configure())
```

Skip the email prompt if already configured. The default device selects CUDA when available and CPU otherwise. On a shared computer use the terminal-only email setting instead. For existing local FITS files, no JSOC registration is required; see the [HMI input layout](../CONFIGURATION.md#local-fits-files).

## 2. Define the observations

### Start with one HMI observation

Begin with the reference slot used throughout the gallery. For this date 11:59:23 UTC corresponds to 12:00 TAI. The continuum exposure began at 11:59:08.900 UTC. The catalogue records the actual exposure time rather than the nominal requested slot. Use `local=True` if the FITS files are already available.

```python
first = ssc.plan(start="2023-07-01 11:59:23", data_dir="hmi",
                 out_dir="july", local=False,
                 formats=("csv", "sqlite", "png", "fits", "html"))
preview = first.summary()
print(preview)
if preview["blockers"]:
    raise RuntimeError(preview["blockers"])
first_catalog = first.run()
print(first_catalog.coverage())
print(first_catalog.failure_table())
print(first_catalog.verify())
region = first_catalog.select(noaa=13354)
print(region.spots().head())
print(region.umbrae()[["spot_id", "parent_spot_id"]].head())
```

Expect one requested slot and three fresh exports for uncached remote input, or zero for local input. A clean preview does not guarantee successful remote acquisition. Inspect `july/report.html` and check for detections, no failures and successful integrity verification. Dev18 with the archived inputs and released weights on CPU returned 28 whole spots and 26 umbrae for NOAA 13354; these counts illustrate the workflow, not accuracy. Keep `july/` and the original FITS files for the gallery. See [reference observation](../science/index.md#reference-observation).

### Extend to a time series

Choose the observation interval and sampling cadence. Here we request a three-hour interval at 60-minute cadence. Times are UTC; the end of the interval is exclusive.

```python
start = "2023-07-01 11:59:23"
end = "2023-07-01 14:59:23"
noaa = 13354

request = ssc.plan(
    start=start,
    end=end,
    cadence=60,
    data_dir="hmi",
    out_dir="research-july",
    local=False,
    formats=("csv", "sqlite", "png", "html"),
    columns="magnetic",
    progress=True,
)
preview = request.summary()
print(preview)
if preview["blockers"]:
    raise RuntimeError(preview["blockers"])
```

Set `local=True` if all required observations are already available. The plan checks local readiness without starting inference or exports. For a longer study, change the dates and cadence; consult [Parameters](../PARAMETERS.md) for other controls.

## 3. Generate the catalogue

```python
catalog = request.run()
```

SSC acquires the required continuum images, line-of-sight magnetograms and HARP bitmaps, identifies sunspots and umbrae, calculates measurements and writes the selected products. There is no need to download or segment the images separately.

Wait until the run finishes, including final report generation. If interrupted, repeat the same request to resume compatible observations. See [Streaming](../STREAMING.md) for long runs and recovery.

## 4. Verify the catalogue

```python
print(catalog.coverage())
print(catalog.failure_table())
print(catalog.verify())
```

Check that the requested slots have been processed and investigate missing or failed observations before drawing conclusions. A successful integrity check does not establish complete coverage or scientific accuracy. Open the generated `report.html` to inspect the results and segmentation images.

A processed patch with no detections is not equivalent to a missing observation. See [Verification](../../VERIFICATION.md) and [Troubleshooting](../start/troubleshooting.md).

## 5. Extract scientific measurements

You can reopen the saved catalogue in a later session without repeating inference.

```python
catalog = ssc.open_catalog("research-july")
region = catalog.select(noaa=noaa)

spots = region.spots(
    columns=["area_msh", "unsigned_flux_mx", "quality_flags"]
)
umbrae = region.umbrae()
regional = region.regions()

print(spots.head())
print(umbrae.head())
print(regional.head())
```

Coverage describes requested exposures; regional tables describe HARP and NOAA groups; feature tables describe individual whole spots and umbrae. Use `spots()` and `umbrae()` to count each feature once per exposure rather than counting separate continuum and magnetic measurement rows.

Whole-spot area includes its umbrae. Feature identifiers are local to an exposure and do not track physical spots through time. See [Choosing results](../OUTPUTS.md) for other table views and the [Data dictionary](../DATA_DICTIONARY.md) for units, definitions and quality flags.

## 6. Analyse and visualise

```python
area_fig = region.plot_evolution("area_msh")
area_fig.savefig("area-evolution.png")

flux_fig = region.plot_evolution("unsigned_flux_mx")
flux_fig.savefig("flux-evolution.png")
```

Inspect the regional time series alongside coverage and quality flags. Each HARP is plotted separately; do not sum overlapping patches without checking for duplicate features. Area is expressed in millionths of a solar hemisphere. Magnetic outputs are experimental and require appropriate scientific interpretation.

This short interval demonstrates the analysis workflow, not a statistically representative study or a validated physical trend. Extend the observation period and define suitable quality and scientific acceptance criteria for your investigation.

## 7. Export and preserve

```python
region.export(
    "noaa-13354-results",
    formats=("csv", "sqlite"),
    columns="magnetic",
)
region.report("noaa-13354.html", columns="magnetic")
```

Use a fresh export directory. Preserve the complete original run directory (including the hidden private index), original FITS inputs, model identity and software version. Keep the manifest, run configuration, methods summary and citation metadata with your research records. Review private paths before sharing.

See [Reproducibility](../REPRODUCIBILITY.md) for exact replay and provenance, and [Examples](../gallery/index.md) for specialised scientific analyses.
