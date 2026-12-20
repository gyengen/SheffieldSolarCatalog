# 2. Morphology and structure

Which umbral cores belong to each whole sunspot? Group umbrae by `parent_spot_id` within a single exposure and HARP, compute each parent's umbral area fraction, and inspect projected shape metrics on the largest spot.

## Run the example

Run from the workspace containing `july/` (created in [4. Online example](../start/online.md)).

```python
import ssc

# Reopen NOAA 13354 and index whole spots by their local spot_id
region = ssc.open_catalog("july").select(noaa=13354)
parents = region.spots(columns="all").set_index("spot_id")
cores = region.umbrae()

# Aggregate umbral count and area per parent spot, then inspect the largest parent
by_parent = cores.groupby("parent_spot_id")
summary = by_parent.area_msh.agg(["size", "sum"])
summary["fraction"] = summary["sum"] / parents.area_msh
print(summary)

largest_id = parents.n_pixels.idxmax()
print(parents.loc[largest_id, [
    "umbra_count", "umbra_fraction",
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

*(The printed `fraction` values are decimals—e.g. `0.2401` = 24.01%—and match the precomputed `umbra_fraction` column on `parents`.)*

Twelve of the 28 whole spots are resolved into umbra and penumbra; the other 16 are marked `unsplit` and have no measured umbral fraction (treating missing fractions as zero would change the physical question).

The largest parent (ID **3**) has an equivalent surface diameter of **38,780 km** (the diameter of a circle with the same corrected surface area), while its eccentricity (**0.759**) and circularity (**0.316**) describe the projected image-plane mask.

---

**See also:** [7. Quality and reproducibility](quality.md) · [Morphology definitions](../DATA_DICTIONARY.md#morphology-and-structure)

[All case studies](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight case studies</a> · [Next: 3. Intensity and contrast →](intensity.md)
