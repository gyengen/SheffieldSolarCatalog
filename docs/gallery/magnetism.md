# Magnetic properties

Does a negative mean imply that every pixel has negative polarity? Inspect the signed field and both flux contributions for the same whole spot. These are experimental estimates.

## Run the example

Use the single observation from [your first HMI run](../guide/index.md#start-with-one-hmi-observation). Run this code from the directory containing `july/`. The reference results use SSC 0.2.0.dev18 on CPU, NOAA 13354, HARP 9729, on 1 July 2023 at 11:59:08.900 UTC.

```python
import ssc

region = ssc.open_catalog("july").select(noaa=13354)
rows = region.measure()
field = rows[
    (rows.obs_type == "magnetogram")
    & (rows.feature == "whole_spot")
    & (rows.spot_id == 3)
].iloc[0]
print(field[[
    "quantity", "mean", "unit", "flux_valid_fraction",
    "positive_flux_mx", "negative_flux_mx",
    "signed_flux_mx", "unsigned_flux_mx",
]])
```

## Read the result

![Negative radial field estimates in blue and positive estimates in red](../assets/field.png)

*Estimated radial field with display limits of ±1,500 G. SDO/HMI data courtesy of NASA/SDO and the HMI science team.*

The mean radial estimate is **−574.88 G**. The field covers the entire mask. Positive flux contributes +8.81 × 10²⁰ Mx and negative flux contributes −7.62 × 10²¹ Mx. Both polarities occur even though the net flux is negative.

The signed total is −6.74 × 10²¹ Mx. The unsigned total is 8.50 × 10²¹ Mx. Compute flux by integrating the field over individual pixel surface areas. A signed pixel mean alone does not give either total.

[Why the catalogue mean differs from a LOS mean](../science/index.md#from-the-los-magnetogram-to-flux)

[All HMI examples](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight examples</a>
