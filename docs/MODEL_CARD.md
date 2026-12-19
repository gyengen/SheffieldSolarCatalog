# Sunspot segmentation

The [reference U-Net](https://github.com/cjing00923/Automated-Sunspot-Segmentation) returns one whole-spot mask. The supplied unet_model.pth loaded strictly in the dev8 baseline and repeated CPU inference reproduced the whole-spot and umbra labels across ten numbered patches on 1 July 2023. Independent reference accuracy and checkpoint training identity remain unknown. See [the model guide](MODEL_RELEASE.md).

SSC rotates the 4096 × 4096 continuum north-up, applies limb-darkening correction, masks beyond 0.99 solar radii, fills invalid samples only in the model input, scales to 8-bit grayscale levels and flips vertically. It uses a 1024-pixel tile stride and 256-pixel overlap and merges 16 overlapping predictions by a cosine-weighted FP32 mean, flips back and retains probabilities strictly above 0.5. The upstream maximum merge can give different masks. The integration tests check the SSC blending arithmetic separately from trained-model accuracy.

SSC intersects the result with finite continuum samples and the [member pixels](ALIGNMENT.md) of each aligned, numbered HARP (bitmap codes 33 and 34). Connectivity is eight and the retained contour area must exceed one square pixel. Continuous outer masks can merge adjoining spots. The cutoff cannot eliminate all small islands. SSC flags any remaining shared detections.

## Umbra separation

Since 0.2.0.dev18, SSC fits two clusters to the finite, limb-darkening-corrected continuum intensities inside each whole spot. It uses the original prepared values without the U-Net’s 8-bit conversion. At least two distinct intensities are needed.

For eligible spots, each candidate threshold t partitions occupied intensities into two classes. Let n₁ and n₂ be the class sizes and S₁ and S₂ their summed intensities. SSC chooses the threshold maximising

> S₁² / n₁ + S₂² / n₂

This minimises the within-class sum of squared deviations because the total sum of squared intensities is fixed. Ties favour the lowest threshold. The darker class is restricted to the parent mask and filtered for connected cores. No random initial centres are needed.

Let B and D denote the brighter and darker cluster means. SSC requires B > 0 and

> **Relative contrast = (B − D) / B ≥ 0.15**

For example, means of 50,000 and 42,500 meet the threshold exactly. Multiplying both by the same positive factor preserves the ratio. This is a comparison within one spot. The [reported intensity contrast](gallery/intensity.md) uses a separate background estimate.

SSC retains eight-connected components of the darker cluster with at least two pixels and contour area above one square pixel. A single whole spot can have several cores. If the fit or contrast check fails, or no component survives, SSC marks the spot `unsplit`. Whole-spot measurements remain available. Umbra and penumbra-only areas are unavailable.

## Relationship to published methods

[Chen et al. (2025)](https://doi.org/10.3847/1538-4357/adac5e) used MorphACWE to produce training pseudo-labels for the outer-mask model. [Wang et al. (2026), Section 3.3](https://doi.org/10.3847/1538-4357/ae22d6) motivated the two-cluster approach. The 15% criterion is an SSC adaptation. MorphACWE remains an explicit legacy comparison in `ssc.validation`.

Through dev17, SSC required two histogram peaks with minimum height 10 pixels, prominence 2 counts and separation 90 bins. A small population could fail solely because too few pixels occupied one bin. The current relative criterion removes that dependence. The alignment record retains the disc maximum for diagnostics and lists unsplit spot IDs.

A continuous intensity gradient can still produce two distinct means. Noise can fragment cores, and spatial sampling can dilute contrast in small structures. The threshold was selected in an exploratory HMI pilot. Its performance on independent observations remains to be established. An unresolved parent does not establish a physical pore. [Inspect the example](gallery/quality.md) before using counts.

Independent outer and inner mask validation is pending. No new training was performed. The [verification results](../VERIFICATION.md#interpretation) distinguish software checks from independent tests of segmentation accuracy.

## Checkpoint procedure

See [licensing and reuse](about/licensing.md) for the rights holders and status of each checkpoint. The SSC core licence does not grant permission to redistribute model weights.

Use `SSC_UNET_CHECKPOINT` for an existing file, or set `SSC_UNET_MODEL_URL` to a trusted HTTPS URL and `SSC_UNET_MODEL_SHA256` to an independently supplied checksum. SSC stages a missing file and checks a supplied digest before moving it into the cache. PyTorch uses `weights_only=True` and strict state loading. Keep the cache private. For scientific distribution archive a licence-cleared checkpoint with a persistent identifier, file size, exact SHA-256 and training/evaluation description. The model must be matched to this preprocessing and merger before recommending it for scientific use.

The generated offline fixture deliberately bypasses inference. It has no connection to the original training data.

