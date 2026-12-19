# Active-region properties

How many detections belong to a region? Start with the region table and reproduce the whole-spot total from the feature view. Keep the exposure and patch identifiers together.

## Run the example

Use the single observation from [your first HMI run](../guide/index.md#start-with-one-hmi-observation). Run this code from the directory containing `july/`. The reference results use SSC 0.2.0.dev18 on CPU, NOAA 13354, HARP 9729, on 1 July 2023 at 11:59:08.900 UTC.

```python
import ssc

catalog = ssc.open_catalog("july")
print(catalog.coverage()[["status", "regions"]])
region = catalog.select(noaa=13354)
print(region.regions().to_string(index=False))
spots = region.spots()
print(len(spots), len(region.umbrae()))
print(spots.area_msh.sum(skipna=False))
```

## Read the result

Ten numbered patches were processed in this slot. NOAA 13354 has **28 whole spots and 26 cores**. Its whole spots cover **975.4453 MSH** with an estimated unsigned flux of **2.452 × 10²² Mx**.

The area includes the cores and the unsplit parents. Adding either the umbral rows or the second image channel would count some area twice. The regional flux covers the retained spots. The [field model](modelling.md) uses a wider footprint, including non-spot pixels.

[Check shared pixels between HARPs](../ALIGNMENT.md#membership-check)

[All HMI examples](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight examples</a>
