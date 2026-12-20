# 4. Magnetic properties

Does a negative mean magnetic field imply that every pixel inside a spot has negative polarity? Inspect the signed estimated radial field and separate positive/negative flux contributions for the largest whole spot. **All magnetic measurements are experimental.**

## Run the example

Run from the workspace containing `july/` (created in [4. Online example](../start/online.md)). We read directly from `region.measure()` filtered to `obs_type == "magnetogram"` so `quantity` (`radial_field_estimate`) and `mean` reflect the magnetogram channel directly.

```python
import ssc

# Reopen NOAA 13354 and find the largest whole spot
region = ssc.open_catalog("july").select(noaa=13354)
spots = region.spots(columns="all")
largest_id = int(spots.loc[spots.n_pixels.idxmax(), "spot_id"])

# Extract the magnetogram measurement row for that whole spot
rows = region.measure()
field = rows[
    (rows.obs_type == "magnetogram")
    & (rows.feature == "whole_spot")
    & (rows.spot_id == largest_id)
].iloc[0]
print(field[[
    "quantity", "mean", "unit", "flux_valid_fraction",
    "positive_flux_mx", "negative_flux_mx",
    "signed_flux_mx", "unsigned_flux_mx",
]])
```

## Read the result

![Negative radial field estimates in blue and positive estimates in red](../assets/field.png)

*Estimated radial magnetic field for NOAA 13354 (display saturated at ±1,500 G). SDO/HMI data courtesy of NASA/SDO and the HMI science team.*

For whole spot **3**, the pixel-averaged estimated radial field is **−574.88 G** across 100% usable samples (`flux_valid_fraction = 1.0`):

- **Positive flux:** $+8.81 \times 10^{20}\,\text{Mx}$
- **Negative flux:** $-7.62 \times 10^{21}\,\text{Mx}$
- **Signed total:** $-6.74 \times 10^{21}\,\text{Mx}$ · **Unsigned total:** $8.50 \times 10^{21}\,\text{Mx}$

Both polarities appear inside the spot even though the net flux is strongly negative. Because flux weights every pixel by its individual spherical surface area before summing, an unweighted pixel mean cannot reproduce either flux total.

---

**See also:** [From the LOS magnetogram to flux](../science/measurements.md#from-the-los-magnetogram-to-flux)

[All case studies](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight case studies</a> · [Next: 5. Active-region properties →](regions.md)
