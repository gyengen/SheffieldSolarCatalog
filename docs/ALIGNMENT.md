# 1. Image alignment and HARP membership

Before running segmentation or measuring active regions, SSC rotates each Solar Dynamics Observatory / Helioseismic and Magnetic Imager (SDO/HMI) continuum image and line-of-sight magnetogram north up and verifies that every HMI Active Region Patch (HARP) bitmap aligns onto the same pixel grid.

## Continuum-to-magnetogram registration

The continuum image is the reference grid (see [3. Area, coordinates, and magnetic flux](science/measurements.md) for coordinate conventions and area equations). After north-up rotation, SSC removes symmetric padding to preserve the original 4096 × 4096 HMI sampling and dimensions.

Before inference, SSC transforms nine continuum control points into magnetogram pixel coordinates via their World Coordinate Systems (WCS). A mismatch exceeding 0.5 pixel or a different image shape rejects the pair. This engineering tolerance requires broader multi-observation calibration. No further resampling is performed after north-up rotation.

These checks compare angular coordinates at each file's recorded pointing—they do not compensate for solar rotation between exposures, and HARP record times (`T_REC`) can differ from HMI exposure times (`DATE-OBS`) even at the same nominal slot.

## HARP TAN projection and bitmap membership

For `hmi.Mharp_720s` bitmap files, SSC converts the parent CCD reference pixel, patch offset, plate scale, and roll into a local gnomonic (TAN) projection and checks the patch origin against the FITS reference coordinate (`CRVAL`) within 0.5 pixel. It projects the patch corners onto the prepared continuum grid and maps each target pixel centre back to the nearest source bitmap class.

| HMI bitmap code | Meaning ([Bobra et al. 2014, Table A.2](https://doi.org/10.1007/s11207-014-0529-3)) | Retained by SSC? |
| ---: | --- | --- |
| `1` | Weak-field pixel outside the HARP | No |
| `2` | Strong-field pixel outside the HARP | No |
| `33` | Weak-field member of this HARP | **Yes** |
| `34` | Strong-field member of this HARP | **Yes** |

SSC intersects the full-disc U-Net prediction with finite continuum samples and member pixels (`33` and `34`) of each **NOAA-numbered** HARP before labelling connected components. The optional YOLOv5x coverage check uses the same membership rule (including unnumbered HARPs). An independent overlap diagnostic still flags any remaining pixels shared between numbered regions (`overlapping_harp` in `quality_flags` and `alignment.shared_spot_pixels` in `catalog_metadata.json`).

## Error handling

- With `strict=True`, any registration or patch error raises immediately.
- In streaming runs (`streaming=True`, the default), an invalid numbered patch fails the entire observation slot so it can be diagnosed and retried (see [4. Long runs and recovery](STREAMING.md)).
- In in-memory runs (`streaming=False` or `ssc.contour()`), a bad pair skips its observation and an invalid patch skips only its region.

## Reference alignment and membership checks

On the 1 July 2023 12:00:00 TAI reference observation (`tests/data/hmi-20230701.json`):

- **Registration accuracy:** Nine continuum-to-magnetogram control points agreed within $3.21 \times 10^{-10}$ pixels, and all 17 HARP bitmap origins agreed within $5.5 \times 10^{-5}$ pixels. As an independent plausibility check, median absolute radial field over active bitmap codes (`2`, `34`) exceeded quiet codes (`1`, `33`) in all 10 numbered regions.

### Membership check

Across the 10 numbered HARP bounding boxes, restricting masks to member codes `33` and `34` retained 441,163 aligned pixels (before continuum filtering) with **zero shared member pixels** between regions. Comparing the same full-disc U-Net prediction under unfiltered (`bitmap > 1`) versus member-only selection:

| Bitmap selection | Whole-spot entries | Pixel assignments | Distinct spot pixels |
| --- | ---: | ---: | ---: |
| Unfiltered (`bitmap > 1`) | 49 | 19,050 | 18,971 |
| HARP members (`codes 33 and 34`, SSC) | 46 | 18,971 | 18,971 |

The 79 pixels previously double-counted in HARP 9762 had code `2` (strong field belonging to neighbour HARP 9752). Enforcing member codes removes those 3 duplicate entries while preserving all 18,971 distinct spot pixels.

To repeat the offline geometry and optional full-resolution alignment checks (`SSC_TEST_DATA`), see [2. Running the test suite](../TESTING.md#optional-raw-image-and-hardware-checks).

---

[Next: 2. Sunspot segmentation →](MODEL_CARD.md)
