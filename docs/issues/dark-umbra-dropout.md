# 2. Dark-umbra U-Net dropout

**Scientific trade-off** · Introduced in SSC `0.2.0.dev28` · Audited on 21 real SDO/HMI observations across Solar Cycles 24 and 25

When a large sunspot has a very dark umbra, the pre-trained U-Net can mistake the centre of the umbra for the black off-disc background outside the solar limb, punching a hole inside the segmented spot. This page explains why that happens, shows how SSC prevents it with a coordinate-gated input uplift (`soft_25_35`), and documents the trade-offs we considered.

> **Warning (using `unet_model.pth` without SSC core):** The `soft_25_35` uplift is applied inside SSC's inference preprocessing (`ssc/neural.py`). If you download and run the published `unet_model.pth` weights standalone, outside SSC core, the raw model will still drop very dark umbral cores, especially near the limb and in giant active regions. Standalone users must implement an equivalent input floor or mitigation in their own workflow.

## The problem: dark umbral cores mistaken for outer space

In the reference U-Net training setup, pixels outside the solar disc ($r > 0.99\,R_\odot$) are filled with `0.0` (pitch black), and the network predicts a single binary mask (`1 = sunspot`, `0 = both off-disc space and on-disc quiet Sun`). Because 12 of every 16 tiles (`1024 × 1024` pixels) include large black off-disc areas labelled `0`, the trained weights strongly associate wide, smooth, near-zero intensity patches with off-disc space.

Two coupled effects trigger the dropout on real SDO/HMI continuum images:

1. **Limb-tile `GroupNorm` shift:** Every encoder and decoder block in the U-Net uses per-tile `GroupNorm(32, C)`, which normalises activations using each tile's spatial mean and variance. When an active region rotates into an outer limb tile (typically `21–27%` black off-disc pixels on edge tiles and `71–76%` on corner tiles across the annual SDO orbit, for `0.99 R_sun` masking), the tile mean drops and variance spikes, pushing even moderate dark umbrae into the off-disc regime. This explains why the leading spot of **NOAA 13354** is segmented cleanly near disc centre on 30 June 2023, then develops a missed core on 1 July around 17:00 UTC as solar rotation carries it into the west-limb tile.
2. **Intrinsic confusion in giant disc-centre umbrae:** Even in pure interior tiles with zero off-disc pixels, the largest and darkest umbrae ($r_{\text{eq}} \ge 33\,\text{px}$, $I_{\min}/I_{\text{QS}} \le 0.08$, such as NOAA 11944, 11967, 11899, 12192, 12529, and 13590) drop their centres. When both effects combine near the limb, up to 70–86% of the dark umbra can disappear.

![Unmodified U-Net mask versus SSC soft_25_35 mask for NOAA 13354 on 2 July 2023, showing recovery of the 90-pixel missed umbral core](../assets/issue-dark-umbra-noaa13354.png)

*Figure 1. SSC segmentation masks for NOAA 13354 on 2 July 2023 ($r/R_\odot = 0.70$, west-limb tile). Left: unmodified U-Net input leaves a 90-pixel dark-core dropout inside the yellow umbra. Right: SSC `soft_25_35` input uplift recovers the full umbra while keeping outer penumbral contours and surrounding unsplit spots intact.*

## The SSC solution: coordinate-gated `soft_25_35` input uplift

Before running the U-Net, SSC already knows which pixels lie inside the solar disc ($r \le 0.99\,R_\odot$, finite) and which lie outside ($r > 0.99\,R_\odot$, `NaN`). In `ssc/neural.py` (`_normalise`), SSC applies a monotonic floor **strictly to the temporary copy passed to the U-Net (before 8-bit scaling)**:

- **Outside the solar disc ($r > 0.99\,R_\odot$):** Pixels remain strictly `0.0` (pitch black), preserving the exact limb-tile `GroupNorm` regime the U-Net was trained on.
- **Inside the solar disc, at or above $0.35\,I_{\text{QS}}$:** Every quiet-Sun pixel, penumbral filament, light bridge, and bright cavity is **completely untouched** (where $I_{\text{QS}}$ is the on-disc median continuum intensity).
- **Inside the solar disc, below $0.35\,I_{\text{QS}}$:** Deep umbral intensities are mapped linearly from $[0,\,0.35\,I_{\text{QS}}]$ into $[0.25\,I_{\text{QS}},\,0.35\,I_{\text{QS}}]$:

$$
I_{\text{input}} = 0.25\,I_{\text{QS}} + \frac{0.35 - 0.25}{0.35}\,\max(I,\,0), \qquad I < 0.35\,I_{\text{QS}}.
$$

Lifting only deep on-disc umbrae above $0.25\,I_{\text{QS}}$ keeps them clearly separated from black off-disc space (`0.0`) so the U-Net scores them with high confidence ($p > 0.93$) without altering penumbrae, pores, or bright cavities.

> **Note (segmentation input only, zero effect on pixel measurements):** The `soft_25_35` uplift is discarded immediately after the U-Net produces the whole-spot mask. Downstream K-means umbra separation (`ssc.detect.separate_umbrae`) and all brightness, contrast, and continuum statistics continue to read the **original, unmodified** limb-darkening-corrected floating-point continuum intensities.

## Examples across giant active regions

We audited `soft_25_35` on 21 real SDO/HMI observations spanning the top single-spot giants in the Debrecen Photoheliographic Data (DPD 2010–2018) and HMIDD catalogues (NOAA 11967, 11944, 11899, 12529, 12192, 11520, 12673), major Solar Cycle 25 giants (NOAA 13354, 13590, 14079), and three highly fragmented multi-spot negative controls (NOAA 11190, 11652, 11731).

- **17 of 21** observations had dark-umbra dropouts under the unmodified U-Net input (**14,596 missed dark pixels** across 34 holes).
- **`soft_25_35` recovered 14,596 / 14,596 (100%)** of those missed umbral pixels, raising minimum umbral probability from `0.000–0.448` to `0.934–0.964`.
- **Outer boundaries and bright structures stayed intact:** median outer-mask IoU ($I \ge 0.45\,I_{\text{QS}}$) was **0.9972** (range `0.9893–1.0000`), with **0 lost spots** and bright quiet-Sun pockets and light bridges preserved. Tiles with no pixels below $0.35\,I_{\text{QS}}$ (such as fragmented group NOAA 11190) are bit-for-bit unchanged (`IoU = 1.0000`).

![Comparison of unmodified U-Net masks and SSC soft_25_35 masks across NOAA 11967 at disc centre, NOAA 12192 at disc centre, and NOAA 12192 near the west limb](../assets/issue-dark-umbra-examples.png)

*Figure 2. SSC segmentation masks for three Debrecen Cycle 24 giants. Top: NOAA 11967 at disc centre ($r/R_\odot = 0.17$, 584-pixel dropout recovered). Middle: NOAA 12192 at disc centre ($r/R_\odot = 0.37$, 1,302-pixel dropout recovered while preserving enclosed bright pockets). Bottom: NOAA 12192 near the west limb ($r/R_\odot = 0.80$, 2,463-pixel double-umbra dropout recovered while keeping the narrow bright light bridge between the two umbrae cleanly separated).*

## Why we did not choose a post-hoc "dark inside the disc = umbra" rule

A more obvious alternative is to leave the U-Net input untouched and add a post-processing rule afterwards: either morphological hole filling or forcing every on-disc pixel below a fixed intensity threshold to be classified as sunspot/umbra.

We rejected that approach for a deliberate methodological reason: **it bakes the U-Net's failure into the pipeline**. Downstream patching accepts that the neural network has broken down inside dark umbrae and then tries to repair the damaged mask with heuristics, which risk filling real bright cavities enclosed by rings of smaller spots, missing open/non-enclosed limb dropouts, or blindly accepting non-sunspot dark artefacts.

By contrast, `soft_25_35` removes the intensity collision *before* inference so the trained U-Net stays within its accepted operating behaviour and makes the full segmentation decision itself using spatial context (umbra, penumbra, and light-bridge structure). Every run records `input_umbra_floor = "soft_25_35"` in `model_info` for provenance.

---

**See also:** [2. Sunspot segmentation](../MODEL_CARD.md) · [Known issues](index.md) · [1. Readiness and general limitations](../KNOWN_ISSUES.md) · [3. Limitations of magnetic field extrapolation](magnetic-extrapolation.md)
