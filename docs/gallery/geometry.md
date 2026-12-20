# 1. Position and geometry

How much solar surface does a sunspot cover? Compare SSC's two surface-area estimators (in millionths of a solar hemisphere, MSH) on the largest whole spot in NOAA 13354, selecting dynamically by pixel count so the query works even if local IDs change.

## Run the example

Run from the workspace containing `july/` (created in [4. Online example](../start/online.md)).

```python
import ssc

# Reopen the saved catalogue and filter to active region NOAA 13354
region = ssc.open_catalog("july").select(noaa=13354)
spots = region.spots(columns="all")

# Select the largest whole spot by pixel count
spot = spots.loc[spots.n_pixels.idxmax()]
print(spot[[
    "spot_id", "n_pixels", "lat_deg",
    "lon_deg", "lcm_deg", "mu",
    "area_msh", "spherical_area_msh",
    "area_disagreement",
]])
```

## Read the result

On the [1 July 2023 reference run](../science/measurements.md#reference-observation), the largest whole spot has local ID **3**. Its 7,235 pixels are centred at Stonyhurst latitude 15.0281°, Carrington longitude 160.5595°, and central meridian distance +30.8997°, with centroid viewing cosine $\mu = 0.8394$.

| Method | Surface area (MSH) |
| --- | ---: |
| Pixel-centre spherical Jacobian (`area_msh`) | 388.401141 |
| Spherical corners (`spherical_area_msh`) | 388.401114 |

The absolute fractional difference (`area_disagreement`) is $6.95 \times 10^{-8}$. Both estimators share the same segmentation mask and World Coordinate System (WCS)—if your result differs, check `n_pixels` and the input FITS WCS before comparing surface areas.

---

**See also:** [3. Area, coordinates, and magnetic flux](../science/measurements.md#measure-the-surface-area)

[All case studies](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight case studies</a> · [Next: 2. Morphology and structure →](morphology.md)
