# Intensity and contrast

How dark is the largest spot relative to its surroundings? Use the continuum rows. The background is the median positive finite intensity outside retained spots in the rectangular patch.

## Run the example

Use the single observation from [your first HMI run](../guide/index.md#start-with-one-hmi-observation). Run this code from the directory containing `july/`. The reference results use SSC 0.2.0.dev18 on CPU, NOAA 13354, HARP 9729, on 1 July 2023 at 11:59:08.900 UTC.

```python
import ssc

region = ssc.open_catalog("july").select(noaa=13354)
rows = region.measure()
light = rows[rows.obs_type == "continuum"]
family = light[light.parent_spot_id == 3]
print(family[[
    "feature", "spot_id", "unit", "mean",
    "background_intensity", "intensity_contrast",
    "boundary_intensity",
]].to_string(index=False))
```

## Read the result

![Limb-corrected continuum in false colour for NOAA 13354](../assets/intensity.png)

*SDO/HMI continuum. Image courtesy of NASA/SDO and the HMI science team.*

The mean intensity of whole spot 3 is **32,043.72 DN/s**. The local background is **48,535.36 DN/s**. Dividing the first by the second and subtracting one gives −0.340, about 34% below the local proxy.

The two cores have contrasts of −0.509 and −0.679. These values compare each core with the patch background. The 15% segmentation test compares the two cluster means within the parent. Only umbral rows carry an inner-edge intensity. Other activity inside the patch can affect the background, so compare contrasts with the same background convention.

[Continuum preparation](../science/index.md#prepare-a-common-image-grid)

[All HMI examples](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight examples</a>
