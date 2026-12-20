# 3. Intensity and contrast

How dark is the largest sunspot relative to its local quiet-Sun surroundings? Read the limb-corrected continuum rows for one spot family (`whole_spot`, `umbra`, and `penumbra_only`), where `background_intensity` is the median positive finite intensity outside retained spots in the rectangular HARP cutout.

## Run the example

Run from the workspace containing `july/` (created in [4. Online example](../start/online.md)).

```python
import ssc

# Reopen NOAA 13354 and isolate continuum rows for the largest spot family
region = ssc.open_catalog("july").select(noaa=13354)
spots = region.spots(columns="all")
largest_id = int(spots.loc[spots.n_pixels.idxmax(), "spot_id"])

rows = region.measure()
light = rows[rows.obs_type == "continuum"]
family = light[light.parent_spot_id == largest_id]
print(family[[
    "feature", "spot_id", "unit", "mean",
    "background_intensity", "intensity_contrast",
    "boundary_intensity",
]].to_string(index=False))
```

## Read the result

![Limb-corrected continuum in false colour for NOAA 13354](../assets/intensity.png)

*SDO/HMI limb-corrected continuum for NOAA 13354. Image courtesy of NASA/SDO and the HMI science team.*

The printed table contains **four rows** for spot family **3**: one `whole_spot`, two `umbra` cores, and one `penumbra_only` row (remaining pixels after removing both cores):

- Whole spot 3 has a mean intensity of **32,043.72 DN/s** (data numbers per second) against a local quiet-Sun background of **48,535.36 DN/s**, giving an `intensity_contrast` of **−0.340** (~34% below the local proxy).
- Its two umbral cores have contrasts of **−0.509** and **−0.679** relative to the patch background, and are the only rows with `boundary_intensity` populated (mean intensity along umbral pixels adjacent to penumbra). The `penumbra_only` row shows the brighter outer ring.

Remember that `intensity_contrast` compares against the patch quiet-Sun background, whereas SSC's 15% umbral-split threshold compares cluster means *inside* the parent spot. Nearby activity inside the HARP box can shift the local background proxy.

---

**See also:** [Correct limb darkening](../science/measurements.md#correct-limb-darkening)

[All case studies](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight case studies</a> · [Next: 4. Magnetic properties →](magnetism.md)
