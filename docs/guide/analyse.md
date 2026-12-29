# 4. Analyse and export

After [inspecting the segmentation](segmentation.md), you can use the measurements to investigate scientific questions. SSC returns pandas DataFrames, so you can analyse, visualise and export the data using standard scientific Python libraries.

The examples use the `research-july/` catalogue created in Step 2. The reference results below are from the previously measured NOAA 13354 observations; numerical results and local spot IDs can vary with software and model settings. Complete the coverage and integrity checks in [Step 2](workflow.md#3-check-the-completed-catalogue) before analysis.

## 1. Explore available measurements

SSC provides 69 feature-level catalogue columns, including measurements of sunspot geometry, morphology, intensity and magnetic properties. The [Data dictionary](../DATA_DICTIONARY.md) lists their names, scientific definitions and units. You can also discover the available columns directly in Python:

```python
import ssc

# List all available catalogue columns
print(ssc.output_columns("all"))

# Retrieve the definition of a particular measurement
print(ssc.describe("area_msh"))
```

Reopen the catalogue and select both the active-region time series and the single reference observation:

```python
import matplotlib.pyplot as plt

catalog = ssc.open_catalog("research-july")
region = catalog.select(noaa=13354)

observation = catalog.select(
    noaa=13354,
    time="2023-07-01 11:59:08.900"
)

spots = observation.spots(columns=[
    "area_msh",
    "umbra_fraction"
])
```

| Parameter | Description | Unit |
| --- | --- | --- |
| `area_msh` | Projection-corrected whole-sunspot area, including the umbra | MSH (millionths of a solar hemisphere) |
| `umbra_fraction` | Ratio of umbral area to whole-sunspot area | Dimensionless |

Choose the appropriate level of analysis:

| Method | Each row represents |
| --- | --- |
| `spots()` | An individual detected whole sunspot at one observation time |
| `umbrae()` | An individual detected umbral core at one observation time |
| `regions()` | A numbered active-region patch (NOAA/HARP) at one observation time |
| `regions_enriched()` | Same patch with 28 columns including area-weighted centroids, spread bounds, and mean field |

The first two methods accept a named column preset (such as `"basic"`, `"magnetic"`, or `"all"`) or a list of parameter names; `regions()` and `regions_enriched()` return regional summaries. In contrast, `catalog.measure()` returns the full raw table, including whole-spot, umbra and penumbra-only rows in both image channels. Use `spots()` or `umbrae()` when counting individual features.

For morphology, `parent_spot_id` in the umbral table identifies the enclosing whole sunspot within the same observation and HARP. The local IDs are not tracking identifiers across observations.

Continuum intensity and contrast can be retrieved in the same way:

```python
print(observation.spots(columns=[
    "mean", "background_intensity", "intensity_contrast"
]))
```

**Reference output (excerpt: largest whole spot, local ID 3, rounded)**

| Spot ID | Mean intensity (DN/s) | Background intensity (DN/s) | Intensity contrast |
| ---: | ---: | ---: | ---: |
| 3 | 32,043.72 | 48,535.36 | −0.340 |

The mean is measured on the limb-corrected continuum. The background is a local quiet-Sun proxy derived from pixels outside the detected spots in the HARP cutout. The dimensionless contrast is approximately −0.34: the spot is 34% darker than this background. It is not the 15% contrast criterion used for umbral separation.

Magnetic parameters can also be retrieved together using the magnetic column preset:

```python
print(observation.spots(columns="magnetic"))
```

**Reference output (excerpt: same whole spot, rounded)**

| Catalogue parameter | Value | Unit |
| --- | ---: | --- |
| `mean` (estimated radial magnetic field) | −574.88 | G |
| `positive_flux_mx` | +8.81e20 | Mx |
| `negative_flux_mx` | −7.62e21 | Mx |
| `signed_flux_mx` | −6.74e21 | Mx |
| `unsigned_flux_mx` | 8.50e21 | Mx |

Both polarities are present even though the net magnetic flux is negative. The flux values incorporate each pixel's corrected surface area; they cannot be recovered from the unweighted mean field alone. These magnetic measurements are experimental radial-field estimates derived from line-of-sight observations, not directly measured vector radial fields. See [scientific methods](../science/measurements.md#from-the-los-magnetogram-to-flux) for the assumptions and limitations.

## 2. Descriptive statistics

Pandas provides built-in statistical functions that can be applied directly to SSC measurements. For example, summarise the distribution of sunspot areas:

```python
print(spots["area_msh"].describe())
```

**Reference output (rounded)**

| Statistic | Value |
| --- | ---: |
| Count | 28 |
| Mean | 34.84 |
| Standard deviation | 84.33 |
| Minimum | 0.10 |
| 25th percentile | 0.43 |
| Median | 1.08 |
| 75th percentile | 18.30 |
| Maximum | 388.40 |

All area statistics are in MSH except the count. The mean is much larger than the median: this region contains many small spots and a few substantially larger ones.

## 3. Filter and sort measurements

Researchers frequently need to select features that satisfy specific scientific criteria. Select sunspots larger than 20 MSH and sort them by decreasing area:

```python
# Select larger sunspots
large_spots = spots[spots["area_msh"] > 20]

# Sort by area
large_spots = large_spots.sort_values(
    "area_msh", ascending=False
)

print(large_spots[["spot_id", "area_msh"]])
```

**Reference output (rounded)**

| `spot_id` | `area_msh` |
| ---: | ---: |
| 3 | 388.40 |
| 9 | 187.42 |
| 18 | 180.44 |
| 13 | 50.64 |
| 2 | 45.95 |
| 28 | 37.85 |
| 10 | 29.81 |

Seven of the 28 detected sunspots satisfy the selected area threshold. Similar filtering operations can be applied to intensity, magnetic flux, heliographic position or other catalogue parameters.

## 4. Statistical distributions

Histograms are a useful way to explore the distribution of physical properties in a population. Sunspot areas span several orders of magnitude, so a logarithmic transformation makes the distribution easier to inspect while retaining the largest and smallest spots.

```python
import numpy as np

np.log10(spots["area_msh"]).hist()

plt.xlabel("log10 (sunspot area / MSH)")
plt.ylabel("Number of sunspots")
plt.show()
```

![Histogram of base-10 logarithmic whole-sunspot areas for all 28 detected spots in NOAA 13354](../assets/analysis-area-histogram.svg)

*Figure 1. Actual SSC measurements of all 28 whole sunspots in the reference observation (1 July 2023, 11:59:08.900 UTC). Pandas uses its default histogram bins; no spots were excluded.*

A value of zero on the horizontal axis corresponds to 1 MSH; a value of two corresponds to 100 MSH. The logarithmic representation reveals the range of spot sizes more clearly than a linear-area histogram. This is one observation, not an independent population sample across the solar cycle.

## 5. Relationships between physical parameters

Scatter plots allow researchers to investigate relationships between different physical measurements. Compare whole-sunspot area with umbral area fraction:

```python
resolved = spots.dropna(subset=["umbra_fraction"])

resolved.plot.scatter(
    x="area_msh",
    y="umbra_fraction"
)

plt.xlabel("Sunspot area (MSH)")
plt.ylabel("Umbral area fraction")
plt.show()
```

![Scatter plot of whole-sunspot area versus umbral area fraction for 12 resolved sunspots](../assets/analysis-umbra-scatter.svg)

*Figure 2. Actual SSC measurements of 12 resolved sunspots from the same observation. The 16 unsplit spots have no measured umbral fraction and are excluded, not assigned a fraction of zero.*

This example demonstrates how to explore parameter relationships. This small, selected sample is insufficient to establish a general physical relationship.

## 6. Temporal analysis

SSC provides a dedicated method for investigating how active-region properties evolve over time.

```python
region.plot_evolution("area_msh")
plt.ylabel("Total sunspot area (MSH)")
plt.show()
```

Other regional quantities can be plotted with the same method:

```python
# Number of detected whole sunspots
region.plot_evolution("spots")
plt.ylabel("Number of sunspots")
plt.show()

# Number of detected umbral cores
region.plot_evolution("umbrae")
plt.ylabel("Number of umbrae")
plt.show()

# Total unsigned magnetic flux (experimental)
region.plot_evolution("unsigned_flux_mx")
plt.ylabel("Unsigned magnetic flux (Mx)")
plt.show()
```

You can also access the regional measurements directly for your own temporal analysis:

```python
print(region.regions())
```

**Reference output for the three hourly observations in Step 2 (selected columns, rounded)**

| Time (UTC, 1 July 2023) | Sunspots | Umbrae | Area (MSH) | Unsigned flux (Mx) |
| --- | ---: | ---: | ---: | ---: |
| 11:59 | 28 | 26 | 975.57 | 2.452e22 |
| 12:59 | 24 | 37 | 985.77 | 2.478e22 |
| 13:59 | 24 | 33 | 989.68 | 2.495e22 |

Here, flux is summed over the detected whole spots, not the entire magnetogram patch. All magnetic quantities are experimental.

### Example: extended temporal evolution

The following figure uses the 19 SSC observations from [Case Study 4: Sunspot group growth](../gallery/noaa-13354-growth.md), sampled every six hours between 26 and 30 June 2023.

![SSC measured total sunspot area increasing from about 9 MSH to over 1100 MSH over five days](../assets/analysis-area-evolution.svg)

*Figure 3. Actual measured whole-sunspot areas from Case Study 4, without its empirical fitted curve. Times are nominal HMI record times in TAI. Only spots south of 20° N in HARP 9729 are included to distinguish NOAA 13354 from neighbouring NOAA 13351.*

The longer sequence shows rapid growth followed by relatively stable area. Download the [Case Study 4 measurements (CSV)](../assets/noaa-13354-growth.csv) to reproduce this plot independently of the shorter tutorial run:

```python
import pandas as pd

growth = pd.read_csv(
    "noaa-13354-growth.csv",
    parse_dates=["time_TAI"]
)

growth.plot(
    x="time_TAI",
    y="ssc_area_msh",
    style="o",
    legend=False
)
plt.xlabel("Observation time (TAI)")
plt.ylabel("Total sunspot area (MSH)")
plt.show()
```

The case-study selection is not the same as the unfiltered regional total returned by `region.plot_evolution()`. Interpret evolution alongside observation coverage and quality flags. A missing observation is not zero area, and individual local `spot_id` values do not identify the same physical spot across exposures.

## 7. Machine learning and multidimensional analysis

SSC provides a multidimensional dataset spanning geometry, morphology, intensity and magnetic properties. Researchers can use existing Python machine-learning libraries such as [scikit-learn](https://scikit-learn.org/) to explore relationships between measurements.

| Approach | Research application |
| --- | --- |
| Supervised learning | Predict a target physical parameter from other measured properties. |
| Unsupervised learning | Identify clusters or populations of sunspots with similar properties. |
| Dimensionality reduction | Explore dominant patterns in multidimensional measurement space. |

### Example: supervised learning with a random forest

Suppose we would like to investigate whether sunspot area can be predicted from intensity contrast and eccentricity. Here, intensity contrast and eccentricity are the input features, and sunspot area is the target.

Scikit-learn is an external library, not part of SSC, and must be installed separately:

```bash
pip install scikit-learn
```

**Prepare the dataset**

```python
data = observation.spots(columns=[
    "intensity_contrast",
    "eccentricity",
    "area_msh"
])

data = data.dropna(subset=[
    "intensity_contrast", "eccentricity", "area_msh"
])

X = data[["intensity_contrast", "eccentricity"]]
y = data["area_msh"]
```

**Reference measurements (first five rows, rounded)**

| `intensity_contrast` | `eccentricity` | `area_msh` |
| ---: | ---: | ---: |
| -0.2702 | 1.0000 | 0.1059 |
| -0.3126 | 0.7434 | 45.9464 |
| -0.3398 | 0.7588 | 388.4011 |
| -0.2733 | 0.6742 | 0.3186 |
| -0.3010 | 0.5840 | 1.1073 |

Intensity contrast is relative to the local quiet-Sun intensity; both input features are dimensionless. The target is in MSH.

**Split the data**

```python
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)
```

**Train a random forest**

```python
from sklearn.ensemble import RandomForestRegressor

model = RandomForestRegressor(random_state=42)
model.fit(X_train, y_train)
```

The example was tested on the 28 measured spots in the reference observation: 22 were used for training and six were held out. It demonstrates interoperability, not predictive validity. For scientific research, use substantially larger, independent samples, explicitly address missingness and selection bias, and split repeated observations by independent active regions or time blocks as appropriate to avoid data leakage. Predictive relationships do not establish causality.

## 8. Export scientific measurements

Selected measurements can be exported using standard pandas functions:

```python
large_spots.to_csv("large-sunspots.csv", index=False)
```

This saves the seven selected sunspots from Section 3 in the reference example.

Alternatively, SSC can export the selected active-region catalogue directly in supported formats:

```python
region.export(
    "noaa-13354-results",
    formats=("csv", "sqlite"),
    columns=["area_msh", "umbra_fraction"]
)
```

For other export options, see the [Parameters reference](../PARAMETERS.md). You can also produce a standalone HTML inspection report with `region.report("noaa-13354.html")`.

Always export into a fresh directory. An exported selection is a standalone snapshot, not a resumable SSC catalogue; it cannot be reopened with `ssc.open_catalog()`. Keep the original run directory and FITS archive for reproducibility.

---

[Next: 5. Long runs and recovery →](../STREAMING.md)
