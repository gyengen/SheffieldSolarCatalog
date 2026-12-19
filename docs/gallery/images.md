# Images and segmentation

Where do the pixels go when a whole spot has no detected core? Read integer labels directly from the saved group. In each map, zero denotes background. Compare nonzero pixels rather than summing the numeric IDs.

## Run the example

Use the single observation from [your first HMI run](../guide/index.md#start-with-one-hmi-observation). Run this code from the directory containing `july/`. The reference results use SSC 0.2.0.dev18 on CPU, NOAA 13354, HARP 9729, on 1 July 2023 at 11:59:08.900 UTC.

```python
import ssc

region = ssc.open_catalog("july").select(noaa=13354)
import numpy as np

group = region[0]
whole = group.label_mask("whole_spot") > 0
cores = group.label_mask("umbra") > 0
outer = group.label_mask("penumbra_only") > 0
unresolved = whole & ~(cores | outer)
assert not (cores & outer).any()
assert not ((cores | outer) & ~whole).any()
print(whole.shape)
for mask in (whole, cores, outer, unresolved):
    print(np.count_nonzero(mask))
```

## Read the result

![Whole-spot outlines in cyan and umbral outlines in pink](../assets/masks.png)

*NOAA 13354 on 1 July 2023. SDO/HMI data courtesy of NASA/SDO and the HMI science team.*

The cutout has 560 rows and 891 columns. Of 17,197 whole-spot pixels, 3,972 are umbral, 12,520 are penumbra only and 705 belong to unresolved spots.

For an external analysis, read the `WHOLE_SPOT`, `UMBRA` and `PENUMBRA_ONLY` FITS extensions. Keep the WCS and the original row order. The PNG outlines are intended for visual checks.

[FITS labels and coordinate grids](../DATA_DICTIONARY.md#images-and-provenance)

[All HMI examples](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight examples</a>
