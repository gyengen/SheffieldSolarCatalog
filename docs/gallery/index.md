# Case studies

Explore worked analyses on a real SDO/HMI active-region observation to see how SSC measures geometry, morphology, intensity, magnetic flux, and data quality.

## Real HMI observation

[![SSC contours on NOAA 13354](../assets/masks.png)](../start/online.md)

The eight case studies below use the `july/` catalogue and FITS files from [Getting started: 4. Online example](../start/online.md). All eight share [one reference observation](../science/measurements.md#reference-observation) (1 July 2023, NOAA 13354, HARP 9729) and can be run independently.

<a href="hmi_examples.ipynb" download>Download all eight case studies as one notebook</a>

1. [Position and geometry](geometry.md) — compare surface area estimators and heliographic coordinates.
2. [Morphology and structure](morphology.md) — link umbrae to parent spots and inspect shape metrics.
3. [Intensity and contrast](intensity.md) — measure continuum brightness and umbral contrast.
4. [Magnetic properties](magnetism.md) — inspect signed/unsigned radial flux and polarity contributions.
5. [Active-region properties](regions.md) — reconcile region-level totals with feature rows.
6. [Magnetic field modelling](modelling.md) — run experimental potential-field extrapolation (`region.extrapolate()`).
7. [Quality and reproducibility](quality.md) — inspect `quality_flags`, unsplit spots, and file verification.
8. [Images and segmentation](images.md) — read `whole_spot`, `umbra`, and `penumbra_only` pixel masks directly.
