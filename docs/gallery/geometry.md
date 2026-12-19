# Position and geometry

How much solar surface does a spot cover? Compare two estimators using the same whole spot. Pick the largest continuum mask by pixel count so the selection also works if IDs change.

## Run the example

Use the single observation from [your first HMI run](../guide/index.md#start-with-one-hmi-observation). Run this code from the directory containing `july/`. The reference results use SSC 0.2.0.dev18 on CPU, NOAA 13354, HARP 9729, on 1 July 2023 at 11:59:08.900 UTC.

```python
import ssc

region = ssc.open_catalog("july").select(noaa=13354)
spots = region.spots(columns="all")
spot = spots.loc[spots.n_pixels.idxmax()]
print(spot[[
    "spot_id", "n_pixels", "lat_deg",
    "lon_deg", "lcm_deg", "mu",
    "area_msh", "spherical_area_msh",
    "area_disagreement",
]])
```

## Read the result

The largest whole spot has local ID **3**. Its 7,235 pixels are centred at latitude 15.0281°, Carrington longitude 160.5595° and central meridian distance +30.8997°. The centroid viewing cosine is 0.8394.

| Method | Surface area (MSH) |
| --- | ---: |
| Pixel-centre Jacobian | 388.401141 |
| Spherical corners | 388.401114 |

The absolute fractional difference is 6.95 × 10⁻⁸. Both calculations share the same segmentation. If your result differs, check the pixel count and the WCS before comparing surface areas.

[How the two estimators work](../science/index.md#measure-the-surface-area)

[All HMI examples](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight examples</a>
