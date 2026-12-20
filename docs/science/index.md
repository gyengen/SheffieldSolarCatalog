# Scientific methods

Follow how SSC transforms raw observations from the Helioseismic and Magnetic Imager (HMI) aboard NASA's Solar Dynamics Observatory (SDO) into aligned active-region cutouts, whole-spot and umbral masks, calibrated solar measurements, and optional potential-field models.

## Processing pipeline

| Stage | Topic | What it covers |
| --- | --- | --- |
| [**1. Image alignment and HARP membership**](../ALIGNMENT.md) | Grid registration and HARP selection | Continuum-to-magnetogram registration checks, local TAN projection, HARP member codes 33 and 34, and overlap handling. |
| [**2. Sunspot segmentation**](../MODEL_CARD.md) | Whole spots and umbrae | U-Net whole-spot probability blending, 15% relative-contrast K-means umbra separation, and limitations. |
| [**3. Area, coordinates, and magnetic flux**](measurements.md) | Calibrated measurements | Limb-darkening correction, spherical Jacobian surface area, heliographic coordinates, LOS-to-radial flux, and the 1 July 2023 reference observation. |
| [**4. Magnetic structure and potential fields**](../POTENTIAL.md) | Experimental coronal modelling | Current-free planar FFT solver, polarity inversion line (PIL) diagnostics, decay index, and quality flags. |
| [**5. Model provenance and checks**](../MODEL_RELEASE.md) | Weights and diagnostics | Checkpoint provenance, mirror/checksum overrides, and the optional YOLOv5x HARP coverage check. |

[Start with Stage 1: Image alignment and HARP membership →](../ALIGNMENT.md)

## Method references

- [Scherrer et al. (2012)](https://doi.org/10.1007/s11207-011-9834-2) describe the HMI instrument and observing programme.
- [Thompson (2006)](https://doi.org/10.1051/0004-6361:20054262) defines solar image coordinate systems. [Sun's technical note](https://arxiv.org/abs/1309.2392) explains HMI patch coordinates and equal-area geometry.
- [Bobra et al. (2014)](https://doi.org/10.1007/s11207-014-0529-3) document HMI Active Region Patches (HARPs) and bitmap classes.
- [Chen et al. (2025)](https://doi.org/10.3847/1538-4357/adac5e) describe whole-spot segmentation. [Wang et al. (2026)](https://doi.org/10.3847/1538-4357/ae22d6) describe the count procedure that informed the two-cluster fit. See [2. Sunspot segmentation](../MODEL_CARD.md) for where SSC differs.
