# 1. Readiness and general limitations

Before using SSC outputs in a scientific publication, review what has been verified numerically and what remains experimental or pending independent validation. For individual documented failure modes and upstream data/service issues, see the [Known issues overview](issues/index.md).

## Readiness at a glance

| Capability | Current status | Key caveat |
| --- | --- | --- |
| Surface area & heliographic geometry | Numerically verified (conditional on mask & WCS) | Independent of trained-model segmentation accuracy. |
| Whole-spot segmentation (U-Net) | Pre-trained checkpoint verified by SHA-256 | Authors' published Chen et al. (2025) model; 4096 × 4096 HMI images only. |
| Umbral separation (15% relative K-means) | Fixed deterministic rule | Independent umbral-boundary validation against reference annotations is pending. |
| Photospheric LOS-derived magnetic flux & statistics | Numerically verified (with projection caveats) | Continuum-mask overlap only; parallel-ray `B_LOS / p` radial approximation can over-correct inclined fields away from disc centre (`mu >= 0.8` recommended). |
| Potential-field extrapolation & PIL/decay index | **Experimental** | Current-free planar FFT model; cannot measure electric currents or free magnetic energy. |

## Checkpoint provenance and licensing

The [checkpoint registry](../ssc/models.json) pins the SHA-256 digest of the authors' published Chen et al. (2025) U-Net weights (`unet_model.pth`; archival fields such as `epoch` are not yet populated in `ssc/models.json`). See [5. Model provenance and checks](MODEL_RELEASE.md) for mirror/override options and [Licensing and reuse](about/licensing.md#models-and-third-party-code) for the BSD-2-Clause terms.

## Scientific validation

- **Whole spots and umbrae:** The U-Net returns one whole-spot mask; SSC then applies a fixed two-cluster K-means procedure whose independent boundary validation is pending (the published count comparison in Wang et al. 2026 targets total sunspot number rather than umbral boundaries; see [2. Sunspot segmentation](MODEL_CARD.md) and [1. Verification results](../VERIFICATION.md#interpretation)).
- **Fixed resolution:** The model was developed for single-channel 4096 × 4096 HMI continuum images. SSC rejects other dimensions rather than resizing and altering the pixel scale.
- **Active-region scope:** Only NOAA-numbered HARPs are processed; unnumbered HARPs are ignored. SSC has no instance-separation network for merged adjoining spots and no scientifically validated minimum spot-size cutoff beyond the contour-area floor.

## Preprocessing and intensity sensitivity

The U-Net uses per-image min/max scaling and can be sensitive to extreme pixel values. In very dark umbral cores, the unmodified U-Net can confuse dark pixels with black off-disc space; SSC mitigates this via the `soft_25_35` inference input uplift (see [2. Dark-umbra U-Net dropout](issues/dark-umbra-dropout.md) for root cause, empirical audit, and standalone-weight caveats). The [15% relative-contrast K-means check](MODEL_CARD.md#umbra-separation) uses only each individual spot's intensities, so intensity gradients or outliers can create apparent splits while small cores can lose contrast through spatial averaging. Report the `unsplit` fraction by spot size and disc position in population studies.

## Geometry and magnetic field conventions

- **Carrington longitude:** SSC corrects SDO's observer-longitude parallax (`HGLN_OBS`) via $(\text{lcm\_deg} - \text{HGLN\_OBS} + \text{CRLN\_OBS}) \bmod 360^\circ$, matching SunPy's `HeliographicCarrington` frame (see [3. Area, coordinates, and magnetic flux](science/measurements.md#interpret-the-coordinates)). Record the observation timestamp and coordinate convention when comparing external catalogues.
- **Solar radius convention:** Physical areas (`area_km2`), magnetic fluxes, and orthographic potential-field grids all use the IAU 2015 nominal solar radius ($695{,}700\,\text{km}$, recorded in `AREARAD` and `solar_radius_km`), while WCS pixel-to-sky transforms use each FITS header's `RSUN_REF` (`696,000 km` for HMI). Expect a `0.086%` difference in `area_km2` and flux compared with `696,000 km` catalogues such as HMI SHARP (`area_msh` and `area_deg2` are radius-independent).
- **Magnetic projection:** Line-of-sight-to-radial conversion uses a parallel-ray approximation ($p$) at each pixel, while the finite-distance centroid cosine ($\mu$) is stored separately (see [3. Area, coordinates, and magnetic flux](science/measurements.md#from-the-los-magnetogram-to-flux)). In mature sunspots ($\ge 20\,\text{MSH}$), the $1/p$ radial factor (tracked by centroid cosine $\mu$) over-corrects inclined penumbral fields away from disc centre ($\rho = -0.63$ between $\mu$ and $\Phi/A$ in [Case Study 7](gallery/spot-scaling.md)); restrict spot-mask radial-flux comparisons to near disc centre ($\mu \ge 0.8$).

For practical observation selection, temporal studies and the limits of potential fields in complex or flaring active regions, see [3. Limitations of magnetic field extrapolation](issues/magnetic-extrapolation.md). For the upstream 2010–2012 JSOC `hmi.Mharp_720s` `+0.06909°` header rotation mismatch that causes affected slots to be recorded as `failed` in `catalog.coverage()` (and in `coverage.parquet` in published catalogue releases), see [4. Early-mission HMI HARP header rotation mismatch](issues/mharp-header-rotation.md). For JSOC `status=7` rate limits, polling timeouts, and measured bulk-export throughput, see [5. JSOC bulk export limits and polling reliability](issues/jsoc-export-limits.md).

## What remains to be tested

The [reference measurements](guide/analyse.md) demonstrate a single exposure (1 July 2023) and cannot establish completeness, false-detection rates, or population biases. Evaluate those separately against independent annotations across spot sizes, viewing angles, and active regions, keeping unresolved (`unsplit`) detections distinct from missed detections and noting how reference catalogues treat pores and shared penumbrae.

See [1. Verification results](../VERIFICATION.md#interpretation) for the scope of recorded checks and [2. Running the test suite](../TESTING.md) to inspect skipped checks on your machine.

---

**See also:** [Known issues](issues/index.md) · [2. Dark-umbra U-Net dropout](issues/dark-umbra-dropout.md) · [3. Limitations of magnetic field extrapolation](issues/magnetic-extrapolation.md) · [4. Early-mission HMI HARP header rotation mismatch](issues/mharp-header-rotation.md) · [5. JSOC bulk export limits and polling reliability](issues/jsoc-export-limits.md)
