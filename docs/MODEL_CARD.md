# 2. Sunspot segmentation

SSC segments sunspots in two stages: a pre-trained U-Net neural network predicts a full-disc whole-spot probability mask, and a deterministic two-cluster K-means procedure separates darker umbral cores inside each qualifying whole spot.

## Whole-spot segmentation (U-Net)

SSC uses the authors' published [reference U-Net](https://github.com/cjing00923/Automated-Sunspot-Segmentation) (`unet_model.pth`, Chen et al. 2025) to detect whole sunspots on single-channel 4096 × 4096 HMI continuum images. Repeated CPU inference on the 1 July 2023 reference observation produces deterministic whole-spot masks across all 10 numbered HARPs; see [5. Model provenance and checks](MODEL_RELEASE.md) for registry details and [1. Verification results](../VERIFICATION.md#interpretation) for the scope of automated checks versus independent catalogue benchmarking.

Preprocessing and tiling steps:

1. **Prepare continuum:** Build a temporary 8-bit U-Net input copy without modifying the raw floating-point continuum intensities used downstream for K-means and photometry:
   - Rotate the 4096 × 4096 continuum image north up and apply limb-darkening correction.
   - Mask pixels beyond $0.99\,R_\odot$.
   - Softly lift deep finite on-disc intensities ($< 0.35\,I_{\text{QS}}$, where $I_{\text{QS}}$ is the on-disc median intensity) into $[0.25\,I_{\text{QS}},\,0.35\,I_{\text{QS}}]$ (`soft_25_35`; see [2. Dark-umbra U-Net dropout](issues/dark-umbra-dropout.md)).
   - Fill invalid (non-finite) pixels with `0.0`, scale to 8-bit greyscale (`0–255`), and flip vertically to match the U-Net training orientation.
2. **Tiled inference & blending:** Tile the image with a 1024-pixel stride and 256-pixel overlap (16 tiles: 1152 × 1152 at corners, 1152 × 1280 along edges, 1280 × 1280 in the interior), merge overlapping predictions with a cosine-weighted 32-bit floating-point (`FP32`) mean, flip back, and threshold strictly at probability $> 0.5$. *(Note: SSC's cosine-weighted mean can differ slightly from the upstream maximum-merge implementation.)*
3. **HARP filtering & labelling:** Intersect the binary mask with finite continuum samples and [HARP member pixels](ALIGNMENT.md) (`codes 33 and 34`) for each NOAA-numbered patch. Retain 8-connected components with **at least 2 pixels** and contour area $> 1\,\text{px}^2$.

Continuous outer masks can merge adjoining spots, and the 1 px² contour floor does not eliminate every small island. SSC flags any pixels shared between numbered HARPs (`overlapping_harp`).

## Umbra separation

Inside each retained whole spot, SSC fits two intensity clusters directly to the finite, limb-darkening-corrected continuum intensities (using the original floating-point values, **not** the U-Net's 8-bit scaling). At least two distinct intensity values are required.

For each candidate threshold $t$ partitioning the spot intensities into a darker class ($n_1$ pixels, sum $S_1$) and brighter class ($n_2$ pixels, sum $S_2$), SSC selects the threshold maximising:

$$
\frac{S_1^2}{n_1} + \frac{S_2^2}{n_2}
$$

Because the total sum of squared intensities is fixed, this exact 1D search globally minimises within-class variance without random initialisation (ties favour the lowest threshold).

Let $B$ and $D$ denote the brighter and darker cluster mean intensities. SSC accepts the split only when $B > 0$ and the relative contrast satisfies:

$$
\frac{B - D}{B} \ge 0.15
$$

For example, cluster means of 50,000 and 42,500 meet the 15% criterion exactly, and scaling both by any positive factor preserves the ratio. Note that this compares clusters *within one spot*. The catalogue's `intensity_contrast` column uses a separate quiet-Sun patch background (see [Explore available measurements](guide/analyse.md#1-explore-available-measurements)).

SSC retains 8-connected components of the darker cluster with at least 2 pixels and contour area $> 1\,\text{px}^2$ (one whole spot can contain multiple umbral cores). If the fit or contrast check fails, or no component survives, SSC marks the spot `unsplit`: whole-spot measurements remain available, while `umbra` and `penumbra_only` rows are omitted.

## Relationship to published methods and caveats

- [Chen et al. (2025)](https://doi.org/10.3847/1538-4357/adac5e) used Morphological Active Contours Without Edges (`MorphACWE`) to create training pseudo-labels for the U-Net; `MorphACWE` is retained only for explicit offline comparison in `ssc.validation`.
- [Wang et al. (2026), Section 3.3](https://doi.org/10.3847/1538-4357/ae22d6) motivated the two-cluster umbral split. SSC's 15% relative-contrast threshold is an SSC adaptation (replacing an earlier histogram-peak rule that depended on pixel count per bin).
- **Limitations:** Continuous intensity gradients can still trigger two clusters, noise can fragment cores, and spatial averaging can dilute contrast in small structures. An `unsplit` spot does not prove the physical absence of an umbra (see [known limitations](KNOWN_ISSUES.md)). Independent validation of outer and inner boundaries remains open; see [1. Verification results](../VERIFICATION.md#interpretation).

## Weights and loading safety

Use `ssc download-model` (or `ssc.download_model()`) to download and SHA-256-verify the published BSD-2-Clause `unet_model.pth` checkpoint automatically; see [1. Install SSC and model](start/install.md#3-download-the-u-net-model), [5. Model provenance and checks](MODEL_RELEASE.md) (for local paths, custom mirrors, and digest overrides), and [Licensing and reuse](about/licensing.md#models-and-third-party-code). PyTorch loads weights strictly with `weights_only=True`.

The synthetic offline fixture (`ssc.example()`) intentionally bypasses U-Net inference and uses a fixed synthetic threshold.

---

[Methods overview](science/index.md) · [← 1. Image alignment and HARP membership](ALIGNMENT.md) · [Next: 3. Area, coordinates, and magnetic flux →](science/measurements.md)
