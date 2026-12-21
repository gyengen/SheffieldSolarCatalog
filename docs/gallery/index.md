# Case studies

The first eight examples explore a single observation from the Helioseismic and Magnetic Imager on the Solar Dynamics Observatory (SDO/HMI). The ninth follows the same active region over time.

## Active-region evolution

[**9. Magnetic evolution of NOAA 13354**](noaa-13354.md) compares 19 magnetograms with published findings on unsigned magnetic flux and the spatial organisation of the magnetic field. This time series is separate from the single-observation notebook below.

## Real HMI observation

![Stylised whole-spot and umbral contours on NOAA 13354](../assets/masks.png)

*NOAA 13354 (HARP 9729) on 1 July 2023. SDO/HMI data courtesy of NASA/SDO and the HMI science team.*

Case studies 1–8 use the `july/` catalogue generated in [4. Online example](../start/online.md) on the [1 July 2023 reference observation](../science/measurements.md#reference-observation) (`11:59:08.900 UTC`, NOAA 13354, HARP 9729). Each script runs independently from the folder containing `july/`; **Case studies 6 and 7** also require the original `hmi/` FITS directory on disk.

<a href="hmi_examples.ipynb" download>Download the notebook for case studies 1–8</a>

| Case study | Focus | What you will explore |
| --- | --- | --- |
| [**1. Position and geometry**](geometry.md) | Area & coordinates | Compare the spherical Jacobian and spherical-corner surface-area estimators and inspect heliographic coordinates. |
| [**2. Morphology and structure**](morphology.md) | Parent–core links | Group umbrae by parent whole spot, compute umbral area fractions, and inspect shape metrics. |
| [**3. Intensity and contrast**](intensity.md) | Brightness & contrast | Measure limb-corrected continuum intensity, quiet-Sun contrast, and umbral boundary brightness. |
| [**4. Magnetic properties**](magnetism.md) | Experimental radial flux | Inspect signed/unsigned radial flux and positive vs. negative polarity contributions. |
| [**5. Active-region properties**](regions.md) | Regional aggregation | Reconcile active-region totals in `regions()` with whole-spot feature rows. |
| [**6. Magnetic field modelling**](modelling.md) | Experimental extrapolation | Compute height profiles with `region.extrapolate()` and inspect domain quality flags *(needs `hmi/`)*. |
| [**7. Quality and reproducibility**](quality.md) | Audit & unsplit spots | Verify SHA-256 integrity and inspect `unsplit` whole spots by pixel count *(needs `hmi/`)*. |
| [**8. Images and segmentation**](images.md) | Pixel label masks | Read integer `whole_spot`, `umbra`, and `penumbra_only` masks directly from saved groups. |

[Start with 1. Position and geometry →](geometry.md)
