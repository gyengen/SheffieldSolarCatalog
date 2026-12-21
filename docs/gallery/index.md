# Examples

Use these eight Python examples to explore a single observation from the Helioseismic and Magnetic Imager on the Solar Dynamics Observatory (SDO/HMI). [Example 8](images.md#accessing-images-and-masks-over-time) also shows how to retrieve successive frames from a time series.

## Real HMI observation

![Stylised whole-spot and umbral contours on NOAA 13354](../assets/masks.png)

*NOAA 13354 (HARP 9729) on 1 July 2023. SDO/HMI data courtesy of NASA/SDO and the HMI science team.*

Examples 1–8 use the `july/` catalogue generated in [4. Online example](../start/online.md) on the [1 July 2023 reference observation](../science/measurements.md#reference-observation) (`11:59:08.900 UTC`, NOAA 13354, HARP 9729). Each script runs independently from the folder containing `july/`; **Examples 6 and 7** also require the original `hmi/` FITS directory on disk.

<a href="hmi_examples.ipynb" download>Download the notebook for examples 1–8</a>

| Example | Focus | What you will explore |
| --- | --- | --- |
| [**1. Position and geometry**](geometry.md) | Area & coordinates | Compare the spherical Jacobian and spherical-corner surface-area estimators and inspect heliographic coordinates. |
| [**2. Morphology and structure**](morphology.md) | Parent–core links | Group umbrae by parent whole spot, compute umbral area fractions, and inspect shape metrics. |
| [**3. Intensity and contrast**](intensity.md) | Brightness & contrast | Measure limb-corrected continuum intensity, quiet-Sun contrast, and umbral boundary brightness. |
| [**4. Magnetic properties**](magnetism.md) | Experimental radial flux | Inspect signed/unsigned radial flux and positive vs. negative polarity contributions. |
| [**5. Active-region properties**](regions.md) | Regional aggregation | Reconcile active-region totals in `regions()` with whole-spot feature rows. |
| [**6. Magnetic field modelling**](modelling.md) | Experimental extrapolation | Compute height profiles with `region.extrapolate()` and inspect domain quality flags *(needs `hmi/`)*. |
| [**7. Quality and reproducibility**](quality.md) | Audit & unsplit spots | Verify SHA-256 integrity and inspect `unsplit` whole spots by pixel count *(needs `hmi/`)*. |
| [**8. Images and segmentation**](images.md) | Images and label masks | Read arrays from a saved group and explore a synchronised time series. |

[Start with 1. Position and geometry →](geometry.md)

## Active-region evolution

Compare SSC measurements of NOAA 13354 with published results in [Case study 1. Magnetic evolution](noaa-13354.md), [Case study 2. Sunspot group growth](noaa-13354-growth.md) and [Case study 3. Umbral size and brightness](noaa-13354-brightness.md).
