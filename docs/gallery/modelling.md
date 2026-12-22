# 3. Magnetic field extrapolation: Critical height and polarity separation

**28 bipolar NOAA active regions (2012–2024)** · 28 SDO/HMI magnetograms · Potential-field modelling

Solar eruptions often begin when a twisted magnetic structure rises into a layer of the corona where the overlying magnetic field weakens too rapidly to hold it down. For a simple active region made of two opposite magnetic polarities separated by distance $d$, that tipping point—the *critical height* $h_c$—lies near half the separation, $h_{\mathrm{crit}} \approx d / 2$.

We tested whether three-dimensional potential-field extrapolations computed with SSC reproduce the empirical relationship reported by [Wang et al. (2017)](https://doi.org/10.3847/2041-8213/aa7898) and [James et al. (2022](https://doi.org/10.1051/0004-6361/202243652), [2024)](https://arxiv.org/abs/2409.02695). SSC (`0.3.0.dev1`) prepared the radial magnetic maps and extrapolated the coronal potential field. We used separate analysis code to follow the measurement procedure of James et al. (2022) across 28 simple bipolar active regions. One megametre (Mm) equals 1,000 km.

Read [2. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md) before interpreting these results. This comparison checks SSC’s extrapolation against published potential-field studies—it is not an independent observational test of the real coronal magnetic field.

## How high before the overlying field gives way?

As you move upward above an active region, the horizontal magnetic field $B_h(h)$ that arches between its opposite polarities gets weaker. The **magnetic decay index** measures how steeply that field falls off with height $h$:

$$
n(h) = -\frac{\mathrm{d}\ln B_h(h)}{\mathrm{d}\ln h}.
$$

In the ideal torus-instability model, an embedded magnetic flux rope becomes unstable to runaway expansion once it reaches the height $h_c$ where $n(h)$ crosses **$1.5$**.

Three published SDO/HMI potential-field studies measured how $h_c$ scales with the separation $d$ between opposite magnetic polarities:

- **Wang et al. (2017)** studied 60 M- and X-class flaring regions and found a linear slope of **0.54** overall, matching the rule of thumb $h_{\mathrm{crit}} \simeq d / 2$.
- **James et al. (2022)** followed 42 active regions across the solar disc and fitted **$h_c = (0.52 \pm 0.04)\,d + (4.55 \pm 2.27)\,\mathrm{Mm}$** for 34 bipolar regions.
- **James et al. (2024)** extended the analysis to 21,584 daily HMI and MDI magnetograms and reported **$h_c = 0.50\,d + 7.35\,\mathrm{Mm}$** ($r = 0.854$).

## Testing SSC on 28 bipolar active regions

Before running any extrapolations, we selected **28 independent, simple bipolar (`BETA`) NOAA active regions** from 2012–2015 and 2021–2024 (excluding NOAA 13354, used in Case Studies 1 and 2). Every region sat within $30^\circ$ of disc centre, had clean HMI quality flags, occupied its own HARP patch, and spanned a broad range of sizes from compact ($d = 14.7\,\mathrm{Mm}$) to wide ($d = 133.9\,\mathrm{Mm}$). Four further candidates were excluded during photospheric screening—before any modelling—because they exceeded $30^\circ$, were strongly flux-imbalanced, or lacked a clear bipolar layout.

For each region, SSC remapped the 45-second HMI magnetogram onto a tangent plane (`0.5 Mm/pixel` with a `100 Mm` surrounding margin) and computed the planar FFT potential-field extrapolation up to `160 Mm`. We then applied the measurement steps of James et al. (2022):

1. **Polarity separation ($d$):** Smooth the radial field over ~15 Mm, keep pixels above 100 G to exclude quiet-Sun noise, and compute the distance between the flux-weighted positive and negative centres.
2. **Central polarity inversion line (PIL):** Locate the smoothed zero-crossing line strictly in the central sub-region between those two polarity centres, where opposite polarities meet.
3. **Critical height ($h_c$):** Compute $n(h)$ above each central PIL pixel from SSC’s extrapolated volume, discard the lowest `6.5 Mm` (where photospheric noise can cause spurious crossings), find the lowest upward crossing of $n = 1.5$, and average those heights along the PIL.

## Critical height tracks polarity separation

Every one of the 28 active regions yielded a clean crossing along its central PIL, closely following the published empirical trend.

![SSC critical heights across 28 bipolar active regions closely follow the published linear relations of James et al. (2022) and James et al. (2024).](../assets/critical-height-separation.svg)

*Figure 1. Blue points show SSC measurements for all 28 active regions, with vertical bars indicating the $\pm 1\sigma$ spread along each central PIL. Filled circles lie within SSC’s planar curvature warning limit ($0.1\,R_\odot \approx 69.6\,\mathrm{Mm}$, $n = 26$); open circles mark the two diffuse regions above it (`NOAA 13134` and `NOAA 13479`). The orange line and shaded band show the least-squares fit and 95% confidence band across all 28 regions, lying almost directly over the dashed line of James et al. (2022).*

Across all 28 active regions, the least-squares fit is **$h_c = (0.52 \pm 0.07)\,d + (4.9 \pm 4.5)\,\mathrm{Mm}$** ($r = 0.84$, median $h_c / d = 0.60$). That agrees with James et al. (2022)’s bipolar relation to within **0.003 in slope** and **0.3 Mm in intercept**, with a mean offset of just **+0.5 Mm** against James et al. (2022) and **−1.1 Mm** against James et al. (2024) (root-mean-square deviation **10.5 Mm** against both).

The two points well above the line (`NOAA 13134` at `83.5 Mm` and `NOAA 13479` at `88.6 Mm`) are weak, diffuse regions whose crossings exceed SSC’s `69.6 Mm` planar curvature limit—precisely the regime where James et al. (2024) also noted elevated critical heights under near-quiet-Sun conditions. Among the 26 regions below `69.6 Mm`, the correlation tightens to **$r = 0.93$**.

Computing the decay index from SSC’s PIL-averaged horizontal field $\overline{B}_h(h)$ on that same central PIL gives almost identical critical heights (**mean difference 0.07 Mm**, fitted slope $0.53 \pm 0.07$), showing that the order of averaging along the PIL makes very little difference once the central PIL is isolated.

## Watching the decay index rise with height

To see why wider sunspot pairs have higher critical heights, Figures 2 and 3 follow three well-balanced bipolar active regions spanning a fourfold range in polarity separation: `NOAA 12823` ($d = 33.4\,\mathrm{Mm}$), `NOAA 13464` ($d = 58.4\,\mathrm{Mm}$), and `NOAA 13282` ($d = 133.9\,\mathrm{Mm}$).

![Decay-index profiles for NOAA 12823, NOAA 13464, and NOAA 13282 cross n = 1.5 at 20.1, 34.8, and 69.2 Mm respectively.](../assets/critical-height-decay-profiles.svg)

*Figure 2. Mean decay-index profiles $n(h)$ along the central PIL for three representative active regions, with shaded interquartile bands across PIL pixels. Wider polarity separations keep the overlying loops stronger to greater heights, pushing the $n = 1.5$ crossing from 20.1 Mm to 34.8 Mm and 69.2 Mm.*

![Remapped radial magnetograms for NOAA 12823, NOAA 13464, and NOAA 13282 showing opposite polarity centres and the central polarity inversion line between them.](../assets/critical-height-magnetograms.png)

*Figure 3. SSC remapped radial magnetograms for the same three regions. Circles mark the flux-weighted positive (`+`) and negative (`−`) centres connected by their separation $d$; the teal rectangle marks the central inter-polarity sub-region where the main PIL (gold) is detected.*

When opposite magnetic polarities sit close together (`NOAA 12823`), their connecting arches stay low and weaken rapidly with height, crossing $n = 1.5$ at just **20.1 Mm**. Pull the polarities four times further apart (`NOAA 13282`), and the overlying field arches much higher into the corona, delaying the $n = 1.5$ crossing to **69.2 Mm**.

## What this sanity check verifies

SSC’s planar FFT potential-field extrapolation reproduces the published critical-height versus polarity-separation relationship closely across 28 independent bipolar active regions. An independent check on an analytical buried-monopole bipole also confirms that SSC’s FFT solver recovers exact midpoint critical heights to **better than 1%** (`0.01–0.49 Mm`).

**A note on SSC’s built-in `h15_mm` parameter.** In `ssc 0.3.0.dev1`, the convenience output `h15_mm` averages over *every* zero-crossing pixel inside the entire rectangular HARP box rather than just the central inter-polarity PIL. Because more than 95% of those pixels lie in weak quiet-Sun periphery, out-of-the-box `h15_mm` sits systematically higher (~12–14 Mm) and can produce anomalously high crossings in weak compact regions. That behaviour belongs to the default PIL mask—not to the potential-field extrapolation itself.

**What this comparison does not establish.** Both SSC and the reference studies use planar potential-field models driven by photospheric HMI magnetograms. Agreement confirms that SSC’s extrapolation is consistent with published modelling studies; it does not independently prove the accuracy of reconstructed coronal magnetic fields, validity in complex or non-potential active regions, true eruption onset heights, or flare and CME prediction skill.

[Download the 28-region measurements (CSV)](../assets/critical-height-measurements.csv) · [4. Magnetic structure and potential fields](../POTENTIAL.md#data-products-and-model-quality-flags)

**References.**
- D. Wang, R. Liu, Y. Wang, et al. (2017), [Critical Height of the Torus Instability in Two-Ribbon Solar Flares](https://doi.org/10.3847/2041-8213/aa7898), *ApJL* 843, L9.
- A. W. James, D. R. Williams, & J. O’Kane (2022), [Evolution of the critical torus instability height and CME likelihood in solar active regions](https://doi.org/10.1051/0004-6361/202243652), *A&A* 665, A37.
- A. W. James, L. M. Green, G. Barnes, L. van Driel-Gesztelyi, & D. R. Williams (2024), [How does the critical torus instability height vary with the solar cycle?](https://arxiv.org/abs/2409.02695), *arXiv:2409.02695*.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Sunspot group growth](noaa-13354-growth.md) · [Next → Scientific methods](../science/index.md)
