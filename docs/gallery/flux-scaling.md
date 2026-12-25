# 10. Magnetic flux, polarity separation, and critical height

> **Dataset:** 28 bipolar NOAA active regions (2012–2024) · 28 SDO/HMI magnetograms · Active-region photospheric flux & potential-field modelling (`ssc 0.3.2.dev1`)
>
> **SSC parameters evaluated:** `magnetic_structure.active_unsigned_flux_mx`, `magnetic_structure.polarity_separation_mm`, `decay_index.h15_mm`; active signed and polarity-component fluxes have equivalent checks.

Do larger magnetic regions carry more flux, and does their overlying magnetic field weaken at greater heights? We explore these questions using the same 28 simple bipolar regions as [Case Study 9](modelling.md). We also compare SSC’s photospheric magnetic flux with HMI's vector-magnetogram SHARP product.

## How does SSC measure active-region magnetic flux?

SSC estimates radial field from the line-of-sight magnetogram and distinguishes magnetic flux within the active region (where the field smoothed over 5 Mm reaches at least 100 G in magnitude) from flux across the entire rectangular magnetic patch. The latter includes weak surrounding fields and noise, and is useful for tracking a fixed column with height, not for estimating active-region flux alone.

![SSC active unsigned flux versus HMI vector SHARP USFLUX (median ratio 0.97, Pearson correlation r = 0.98); unthresholded rectangular flux has a higher median ratio of 1.87.](../assets/flux-vs-sharp.svg)

*Figure 1. Cross-product comparison against HMI vector-magnetogram SHARP `USFLUX` across all 28 bipolar active regions. Filled navy circles show native `ssc 0.3.2.dev1` `magnetic_structure.active_unsigned_flux_mx` (median `0.97×`, Pearson correlation $r = 0.98$); open orange circles show unthresholded rectangular-ROI `potential_field.unsigned_flux_mx` at $h = 0$ (median `1.87×`, up to `4.4×` on `NOAA 13479`).*

In Figure 1, the unthresholded rectangular flux is a median 1.87 times SHARP `USFLUX`. The active-region measurement (`active_unsigned_flux_mx`) has a median ratio of 0.966, or a signed difference of −3.4%. The median absolute relative difference is 11.2%; 20 of the 28 regions agree within 20%. The Pearson correlation is $r = 0.98$. The measurements use different HMI products and masks, so agreement across the sample does not imply accuracy for each region.

For the next two comparisons we use half the total unsigned flux, matching the single-polarity mean flux convention of the published studies. Both opposite polarities contribute to the total flux; dividing by two avoids counting both ends of a magnetic loop.

## Do regions with wider polarity separations carry more magnetic flux?

![Native SSC single-polarity active flux scales with polarity separation as d^0.96 within the planar limit (log–log Pearson correlation r = 0.65), compared with James et al. (2024).](../assets/flux-vs-separation.svg)

*Figure 2. Single-polarity mean active flux $\bar{\Phi} = \text{active\_unsigned\_flux\_mx} / 2$ versus SSC photospheric polarity separation $d$. Filled navy circles lie within SSC’s planar curvature limit ($h_{1.5} < 69.6\,\mathrm{Mm}$, $n = 25$); open circles mark the three regions at or above it. Subtle grey diamonds show how unthresholded rectangular-ROI flux shifts upward (`1.46×` median above James et al. 2024) as box area grows.*

[James et al. (2024)](https://arxiv.org/abs/2409.02695) reported a power-law exponent of 1.14 for NOAA active regions. Across all 28 SSC regions our exponent is 0.76 ± 0.25 (log–log Pearson correlation $r = 0.51$). For the 25 regions whose critical height lies below the 69.6 Mm planar modelling warning limit, it is 0.96 ± 0.23 (log–log Pearson correlation $r = 0.65$). The HMI vector SHARP flux gives a similar result. Two dispersed, decaying regions have relatively little flux despite their wide separation; excluding just those two gives an exponent of 1.02 ± 0.21. The sample selection matters, and the height limit is not itself a validity cut for photospheric flux.

## Do regions with more magnetic flux have higher critical heights?

![Native SSC critical heights scale with active magnetic flux as Phi^0.34 within the planar limit (log–log Pearson correlation r = 0.66, RMSD 9.8 Mm), compared with James et al. (2024)'s Phi^0.31 law.](../assets/critical-height-vs-flux.svg)

*Figure 3. Native SSC `h15_mm` versus single-polarity active magnetic flux $\bar{\Phi} = \text{active\_unsigned\_flux\_mx} / 2$. Filled navy circles lie within SSC’s planar curvature limit ($n = 25$), yielding $h_{1.5} \propto \bar{\Phi}^{0.34 \pm 0.08}$ (log–log Pearson correlation $r = 0.66$); open circles mark the three regions at or above `69.6 Mm`.*

The published critical-height–flux exponent is 0.31. SSC finds 0.34 ± 0.08 (log–log Pearson correlation $r = 0.66$) for the 25 regions below the planar warning limit, with an RMS difference of 9.8 Mm relative to the published fit. Across all 28 regions the exponent falls to 0.19 ± 0.11 (log–log Pearson correlation $r = 0.32$). Two decaying regions have modelled heights 4.6 and 4.8 times the published expectation, both beyond SSC's planar warning limit. The spread in Figure 3 is therefore important: the selected sample shows a similar trend, but flux alone is a poor predictor of an individual critical height.

## What we learn

SSC's active-region flux is broadly consistent with the separate HMI vector product for this near-disc-centre sample. The fitted scaling relationships are sensitive to sample selection, especially for critical height. These comparisons do not verify the actual coronal field, extrapolations in complex regions, or radial flux near the limb. For photospheric flux comparisons use `magnetic_structure.active_unsigned_flux_mx`, not the unthresholded `potential_field.unsigned_flux_mx`.

Read [6. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md) for the modelling assumptions.

[Download the 28-region flux scaling measurements (CSV)](../assets/flux-scaling-measurements.csv) · [4. Magnetic structure and potential fields](../POTENTIAL.md#pil-diagnostics-and-decay-index)

**References.**
- Y.-M. Wang & N. R. Sheeley Jr. (1989), [Average properties of bipolar magnetic regions during sunspot cycle 21](https://doi.org/10.1007/BF00146521), *Solar Physics* 124, 81–100.
- L. Tian, Y. Liu, & H. Wang (2003), Latitude and Magnetic Flux Dependence of the Tilt Angle of Bipolar Regions, *Solar Physics* 215(2), 281–293.
- M. G. Bobra, X. Sun, J. T. Hoeksema, et al. (2014), [The Helioseismic and Magnetic Imager (HMI) Vector Magnetic Field Pipeline: SHARPs – Space-Weather HMI Active Region Patches](https://doi.org/10.1007/s11207-014-0529-3), *Solar Physics* 289, 3549–3578.
- A. W. James, L. M. Green, G. Barnes, L. van Driel-Gesztelyi, & D. R. Williams (2024), [How does the critical torus instability height vary with the solar cycle?](https://arxiv.org/abs/2409.02695), *arXiv:2409.02695*.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Magnetic field extrapolation: Critical height and polarity separation](modelling.md) · [Next → Scientific methods](../science/index.md)
