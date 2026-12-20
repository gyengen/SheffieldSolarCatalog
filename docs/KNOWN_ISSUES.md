# 4. Known limitations

Before using SSC outputs in a scientific publication, review what has been verified numerically and what remains experimental or pending independent validation.

## Readiness at a glance

| Capability | Current status | Key caveat |
| --- | --- | --- |
| Surface area & heliographic geometry | Numerically verified (conditional on mask & WCS) | Independent of trained-model segmentation accuracy. |
| Whole-spot segmentation (U-Net) | Pre-trained checkpoint verified by SHA-256 | Training/evaluation provenance unconfirmed; 4096 × 4096 HMI images only. |
| Umbral separation (15% relative K-means) | Fixed deterministic rule | Independent umbral-boundary validation against reference annotations is pending. |
| Photospheric magnetic flux & statistics | **Experimental** | Parallel-ray radial approximation; accuracy unverified, especially near the limb and in inclined fields. |
| Potential-field extrapolation & PIL/decay index | **Experimental** | Current-free planar FFT model; cannot measure electric currents or free magnetic energy. |

## Checkpoint provenance and licensing

The [checkpoint registry](../ssc/models.json) pins the SHA-256 digests of the published weights, but the original training dates, exact paper runs, and evaluation splits remain unconfirmed (`paper_checkpoint_identity: unconfirmed`). See [5. Model provenance and checks](MODEL_RELEASE.md) for mirror/override options and [Licensing and reuse](about/licensing.md#models-and-third-party-code) for the BSD-2-Clause (U-Net) and AGPL-3.0 (optional YOLO check) terms.

## Scientific validation

- **Whole spots and umbrae:** The U-Net returns one whole-spot mask; SSC then applies a fixed two-cluster K-means procedure whose independent boundary validation is pending (the published count comparison in Wang et al. 2026 targets total sunspot number rather than umbral boundaries—see [2. Sunspot segmentation](MODEL_CARD.md) and [1. Verification results](../VERIFICATION.md#interpretation)).
- **Fixed resolution:** The model was developed for single-channel 4096 × 4096 HMI continuum images. SSC rejects other dimensions rather than resizing and altering the pixel scale.
- **Active-region scope:** Only NOAA-numbered HARPs are processed; unnumbered HARPs are ignored. SSC has no instance-separation network for merged adjoining spots and no scientifically validated minimum spot-size cutoff beyond the contour-area floor.

## Preprocessing and intensity sensitivity

The U-Net uses per-image min/max scaling and can be sensitive to extreme pixel values. The [15% relative-contrast K-means check](MODEL_CARD.md#umbra-separation) uses only each individual spot's intensities, so intensity gradients or outliers can create apparent splits while small cores can lose contrast through spatial averaging. Report the `unsplit` fraction by spot size and disc position in population studies.

## Geometry and magnetic field conventions

- **Carrington longitude:** SSC adds the FITS observer Carrington longitude (`CRLN_OBS`) to Stonyhurst longitude. An earlier [coordinate comparison](https://github.com/gyengen/SheffieldSolarCatalog/blob/ec0307afe2e93eb0370914c344f6f221621c9867/docs/VALIDATION.md) measured a ~0.0134° difference at tested centroids on that sample; do not apply a constant offset to other observations—record the observer and time convention when comparing catalogues.
- **Magnetic projection:** Line-of-sight-to-radial conversion uses a parallel-ray approximation ($p$) at each pixel, while the finite-distance centroid cosine ($\mu$) is stored separately (see [3. Area, coordinates, and magnetic flux](science/measurements.md#from-the-los-magnetogram-to-flux)). Magnetic accuracy remains unverified, particularly near the limb and in strongly inclined fields.

## What remains to be tested

The [Case studies](gallery/index.md#real-hmi-observation) demonstrate a single exposure (1 July 2023) and cannot establish completeness, false-detection rates, or population biases. Evaluate those separately against independent annotations across spot sizes, viewing angles, and active regions, keeping unresolved (`unsplit`) detections distinct from missed detections and noting how reference catalogues treat pores and shared penumbrae.

See [1. Verification results](../VERIFICATION.md#interpretation) for the scope of recorded checks and [2. Running the test suite](../TESTING.md) to inspect skipped checks on your machine.
