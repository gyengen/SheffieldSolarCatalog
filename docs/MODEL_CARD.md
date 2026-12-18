# Sunspot segmentation

The [reference U-Net](https://github.com/cjing00923/Automated-Sunspot-Segmentation) returns one whole-spot mask. The supplied unet_model.pth loaded strictly in the dev8 baseline and repeated CPU inference reproduced the whole-spot and umbra labels across ten numbered patches on 1 July 2023. Independent reference accuracy and checkpoint training identity remain unknown. See [the model guide](MODEL_RELEASE.md).

SSC rotates the 4096 × 4096 continuum north-up, applies limb-darkening correction, masks beyond 0.99 solar radii, fills invalid samples only in the model input, scales to 8-bit grayscale levels and flips vertically. It merges 16 overlapping predictions by a cosine-weighted FP32 mean, flips back and retains probabilities strictly above 0.5. The upstream maximum merge can give different masks. The integration tests check the SSC blending arithmetic separately from trained-model accuracy.

SSC intersects the result with finite continuum samples and the [member pixels](ALIGNMENT.md) of each aligned, numbered HARP (bitmap codes 33 and 34). Connectivity is eight and the retained contour area must exceed one square pixel. Continuous outer masks can merge adjoining spots. The cutoff cannot eliminate all small islands. SSC flags any remaining shared detections.

## Umbra separation

SSC skips the split when fewer than 20 finite pixels are available because two peaks require at least ten samples each. For every other whole spot, SSC bins its finite foreground intensities on a common 0–255 scale defined by the positive maximum of the prepared disc. It pads both ends of the histogram with zeros. At least two peaks must meet the height (10 pixels), prominence (2 counts) and separation (90 bins) thresholds.

For eligible spots, each candidate threshold t partitions occupied intensities into two classes. Let n₁ and n₂ be the class sizes and S₁ and S₂ their summed intensities. SSC chooses the threshold maximising

> S₁² / n₁ + S₂² / n₂

This minimises the within-class sum of squared deviations because the total sum of squared intensities is fixed. Ties favour the lowest threshold. The darker class is restricted to the parent mask and filtered for connected cores. No random initial centres are needed.

The height threshold counts pixels in one bin. A small or broad intensity population can fail even at substantial contrast. The [real example](gallery/morphology.md) shows how to report unresolved parents. It does not isolate a cause for any individual missed core.

## Relationship to published methods

MorphACWE contributed to training pseudo-labels for the outer-mask model described by [Chen et al. (2025)](https://doi.org/10.3847/1538-4357/adac5e). Inference in this version uses a fixed two-peak screen and K-means based on [Wang et al. (2026), Section 3.3 and Figure 6](https://doi.org/10.3847/1538-4357/ae22d6). MorphACWE is available only through the explicit legacy comparison in `ssc.validation`. There is no automatic fallback.

The paper counts components without two qualifying peaks separately. For eligible regions it places background and umbra in the darker class, then accounts for background when counting. SSC needs pixel masks tied to a parent spot. It excludes background from the fit, solves the two-class sum-of-squares problem per eligible parent and identifies the darker cluster by intensity. This prevents a different crop margin changing the fitted centres at a given intensity scale. A parent can have multiple cores.

The [fixed settings](PARAMETERS.md) specify scaling, endpoint treatment, optimisation and filtering for this implementation. The full-disk maximum is sensitive to bright outliers. Dim or small spots may fail the peak screen. Noise can fragment a core. A component without a retained core is labelled `unsplit`, with no assigned penumbra-only or umbral area. This is a measurement status, not a physical pore classification. Region summaries count whole masks and retained umbral components separately. They do not reproduce the paper's total sunspot number.

Independent outer and inner mask validation is pending. No new training was performed. The [verification results](../VERIFICATION.md#interpretation) distinguish software checks from independent tests of segmentation accuracy.

## Checkpoint procedure

Use `SSC_UNET_CHECKPOINT` for an existing file, or set `SSC_UNET_MODEL_URL` to a trusted HTTPS URL and `SSC_UNET_MODEL_SHA256` to an independently supplied checksum. SSC stages a missing file and checks a supplied digest before moving it into the cache. PyTorch uses `weights_only=True` and strict state loading. Keep the cache private. For scientific distribution archive a licence-cleared checkpoint with a persistent identifier, file size, exact SHA-256 and training/evaluation description. The model must be matched to this preprocessing and merger before recommending it for scientific use.

The generated offline fixture deliberately bypasses inference. It has no connection to the original training data.

