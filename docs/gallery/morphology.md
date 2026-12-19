# Morphology and structure

Which umbrae share a whole spot? Group the cores by their parent within this one exposure and patch. Compare the sum of their surface areas with the area of that parent.

## Run the example

Use the single observation from [your first HMI run](../guide/index.md#start-with-one-hmi-observation). Run this code from the directory containing `july/`. The reference results use SSC 0.2.0.dev18 on CPU, NOAA 13354, HARP 9729, on 1 July 2023 at 11:59:08.900 UTC.

```python
import ssc

region = ssc.open_catalog("july").select(noaa=13354)
parents = region.spots(columns="all").set_index("spot_id")
cores = region.umbrae()
by_parent = cores.groupby("parent_spot_id")
summary = by_parent.area_msh.agg(["size", "sum"])
summary["fraction"] = summary["sum"] / parents.area_msh
print(summary)
print(parents.loc[3, [
    "diameter_km", "eccentricity", "circularity",
]])
```

## Read the result

| Parent | Cores | Core area (MSH) | Fraction of parent |
| ---: | ---: | ---: | ---: |
| 2 | 1 | 11.03 | 24.01% |
| 3 | 2 | 77.02 | 19.83% |
| 6 | 1 | 3.17 | 37.63% |
| 8 | 1 | 4.46 | 50.37% |
| 9 | 5 | 49.06 | 26.18% |
| 13 | 1 | 15.50 | 30.65% |
| 18 | 9 | 43.37 | 24.04% |
| 23 | 1 | 2.95 | 41.91% |
| 24 | 1 | 1.64 | 41.33% |
| 26 | 1 | 3.00 | 64.47% |
| 27 | 1 | 5.07 | 35.06% |
| 28 | 2 | 11.55 | 30.56% |

Twelve of the 28 whole spots have a resolved partition. The other 16 have no measured umbral fraction. Treating them as zero would change the question.

Parent 3 has an equivalent surface diameter of 38,780 km. Its eccentricity (0.759) and circularity (0.316) describe the projected mask. The equivalent diameter is the diameter of a circle with the same corrected area.

[Inspect the unresolved spots](quality.md) · [Shape definitions](../DATA_DICTIONARY.md#morphology-and-structure)

[All HMI examples](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight examples</a>
