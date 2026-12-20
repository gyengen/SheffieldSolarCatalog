# 5. Active-region properties

How many detections belong to an active region, and how do regional totals relate to individual feature rows? Compare the active-region summary (`regions()`) against the summed whole-spot rows (`spots()`), keeping exposure and HARP identifiers together.

## Run the example

Run from the workspace containing `july/` (created in [4. Online example](../start/online.md)).

```python
import ssc

# Inspect run-wide coverage, then reconcile regional and feature totals for NOAA 13354
catalog = ssc.open_catalog("july")
print(catalog.coverage()[["status", "regions"]])

region = catalog.select(noaa=13354)
print(region.regions().to_string(index=False))

spots = region.spots()
print("Whole spots:", len(spots), "Umbrae:", len(region.umbrae()))
print("Summed whole-spot area (MSH):", spots.area_msh.sum(skipna=False))
```

## Read the result

Ten NOAA-numbered HARPs were processed in this slot. NOAA 13354 contains **28 whole spots and 26 umbral cores**, covering **975.4453 MSH** with an experimental unsigned radial flux of **$2.452 \times 10^{22}\,\text{Mx}$**.

Whole-spot totals already include umbral cores and `unsplit` spots—adding umbral rows or the second image channel (`magnetogram`) would double-count area. Note that regional flux covers retained spots only, whereas the [potential-field model](modelling.md) uses the wider rectangular HARP footprint including quiet pixels.

---

**See also:** [Active-region properties schema](../DATA_DICTIONARY.md#active-region-properties) · [HARP membership check](../ALIGNMENT.md#membership-check)

[All case studies](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight case studies</a> · [Next: 6. Magnetic field modelling →](modelling.md)
