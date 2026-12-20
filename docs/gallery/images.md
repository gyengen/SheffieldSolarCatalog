# 8. Images and segmentation

Where do the pixels belong when a whole spot has no detected umbral core? Read integer label masks directly from a saved `SunspotGroup` (`0` = background; compare nonzero masks rather than summing numeric IDs) and partition whole-spot pixels into umbra, penumbra-only, and unresolved (`unsplit`) pixels.

## Run the example

Run from the workspace containing `july/` (created in [4. Online example](../start/online.md)).

```python
import numpy as np
import ssc

# Reopen NOAA 13354 and read integer label masks directly
region = ssc.open_catalog("july").select(noaa=13354)
group = region[0]

whole = group.label_mask("whole_spot") > 0
cores = group.label_mask("umbra") > 0
outer = group.label_mask("penumbra_only") > 0
unresolved = whole & ~(cores | outer)

# Confirm cores and penumbra_only are disjoint and stay inside whole_spot
print("Core/penumbra overlap:", bool((cores & outer).any()))
print("Pixels outside whole_spot:", bool(((cores | outer) & ~whole).any()))
print("Cutout shape:", whole.shape)
for label, mask in (
    ("whole_spot", whole),
    ("umbra", cores),
    ("penumbra_only", outer),
    ("unresolved", unresolved),
):
    print(f"{label}: {np.count_nonzero(mask)}")
```

## Read the result

![Whole-spot outlines in cyan and umbral outlines in pink](../assets/masks.png)

*NOAA 13354 on 1 July 2023. SDO/HMI data courtesy of NASA/SDO and the HMI science team.*

The cutout has **560 rows × 891 columns**. Out of **17,197 whole-spot pixels**:

- **3,972** belong to `umbra`
- **12,520** belong to `penumbra_only`
- **705** belong to unresolved (`unsplit`) spots

For external analysis in other tools, read the `WHOLE_SPOT`, `UMBRA`, and `PENUMBRA_ONLY` FITS extensions directly while preserving the FITS World Coordinate System (WCS) and array orientation (PNG exports are for visual inspection only).

---

**See also:** [FITS labels and coordinate grids](../DATA_DICTIONARY.md#images-and-provenance)

[All case studies](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight case studies</a> · [Next: Scientific methods →](../science/index.md)
