# 12. Magnetic flux, polarity separation, and critical height

> **Dataset:** 28 bipolar NOAA active regions (2012–2024) · 28 SDO/HMI magnetograms · Active-region photospheric flux & potential-field modelling (`ssc 0.3.2.dev1`)
>
> **SSC parameters evaluated:** `magnetic_structure.active_unsigned_flux_mx`, `magnetic_structure.polarity_separation_mm`, `decay_index.h15_mm`; active signed and polarity-component fluxes have equivalent checks.
>
> **Status:** SSC active-region fluxes and potential-field critical heights are **experimental** (see [3. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md)).

Do wider bipolar active regions carry more magnetic flux, and does stronger magnetic flux push the torus-instability critical height higher into the corona? Across 28 simple bipolar active regions within 30° of disc centre, we first cross-check SSC's active-region flux against HMI's vector-magnetogram SHARP product ([Bobra et al. 2014](https://doi.org/10.1007/s11207-014-0529-3)) and then test both scaling laws against [James et al. (2024)](https://arxiv.org/abs/2409.02695).

## Active-region flux versus HMI vector SHARP

SSC estimates the radial field from the line-of-sight magnetogram and reports two photospheric unsigned-flux measures: **active-region flux** (`magnetic_structure.active_unsigned_flux_mx`, integrated only where the 5 Mm smoothed field exceeds 100 G) and **full-patch flux** (`potential_field.unsigned_flux_mx` at $h = 0$, integrated across the entire rectangular HARP box, including quiet-Sun background and noise).

![SSC active unsigned flux versus HMI vector SHARP USFLUX.](../assets/flux-vs-sharp.svg)

*Figure 1. SSC photospheric unsigned magnetic flux compared against HMI vector-magnetogram SHARP `USFLUX` across all 28 bipolar active regions. Filled navy circles show active-region flux (`active_unsigned_flux_mx`); open orange circles show unthresholded full-patch flux (`potential_field.unsigned_flux_mx` at $h = 0$).*

Masking out the quiet-Sun background makes a decisive difference. Unthresholded full-patch flux sits a median **1.87 times** higher than SHARP `USFLUX` (up to 4.4× in diffuse `NOAA 13479`). By contrast, SSC's active-region flux agrees closely with SHARP `USFLUX`: the median ratio is **0.966** (signed difference −3.4%, median absolute difference 11.2%, Pearson correlation $r = 0.98$), with 20 of the 28 regions within 20%.

For the scaling comparisons below we follow the single-polarity mean flux convention of published studies, $\bar{\Phi} = \text{active\_unsigned\_flux\_mx} / 2$, avoiding double-counting both footpoints of each magnetic loop.

## Magnetic flux versus polarity separation

![SSC single-polarity active flux versus polarity separation compared with James et al. (2024).](../assets/flux-vs-separation.svg)

*Figure 2. Single-polarity mean active flux $\bar{\Phi}$ versus SSC photospheric polarity separation $d$. Filled navy circles mark the 25 regions within SSC's planar curvature limit ($h_{1.5} < 69.6\,\mathrm{Mm}$); open circles mark the three regions above it. Faint grey diamonds show how unthresholded full-patch flux shifts upward (median 1.46× above James et al. 2024) as box size grows.*

[James et al. (2024)](https://arxiv.org/abs/2409.02695) found that active-region magnetic flux grows nearly linearly with polarity separation, scaling as $d^{1.14}$ (extending historical bipolar active-region flux–separation relations; [Wang & Sheeley 1989](https://doi.org/10.1007/BF00146521); Tian, Liu, & Wang 2003). In SSC, the exponent is **0.96 ± 0.23** (log–log Pearson correlation $r = 0.65$) across the 25 regions below the 69.6 Mm planar modelling limit, and **0.76 ± 0.25** (log–log Pearson correlation $r = 0.51$) across all 28 regions. HMI's vector SHARP flux shows the same behaviour on this sample: two dispersed, decaying regions carry little flux despite wide separations, and excluding just those two raises SSC's exponent to **1.02 ± 0.21**.

## Critical height versus magnetic flux

![SSC critical heights versus active magnetic flux compared with James et al. (2024).](../assets/critical-height-vs-flux.svg)

*Figure 3. Critical height `h15_mm` versus single-polarity active magnetic flux $\bar{\Phi}$. Filled navy circles lie within SSC's planar curvature limit ($n = 25$), yielding $h_{1.5} \propto \bar{\Phi}^{0.34 \pm 0.08}$ (log–log Pearson correlation $r = 0.66$); open circles mark the three regions at or above 69.6 Mm.*

[James et al. (2024)](https://arxiv.org/abs/2409.02695) reported that critical height scales weakly with flux as $\bar{\Phi}^{0.31}$. For the 25 regions within SSC's planar curvature limit, SSC finds **$h_{1.5} \propto \bar{\Phi}^{0.34 \pm 0.08}$** (log–log Pearson correlation $r = 0.66$, RMS difference 9.8 Mm relative to the published curve). Including the three regions above the planar limit pulls the exponent down to **0.19 ± 0.11** (log–log Pearson correlation $r = 0.32$), driven by two diffuse, decaying regions whose modelled heights are 4.6–4.8 times the published expectation. Flux alone therefore tracks the population trend but has wide region-to-region scatter.

## What we learn

SSC's `active_unsigned_flux_mx` agrees well with HMI's independent vector SHARP product for near-disc-centre active regions and reproduces both published flux scaling trends within SSC's planar modelling range (use `active_unsigned_flux_mx`, not unthresholded `potential_field.unsigned_flux_mx`, for photospheric flux studies). These scaling checks test consistency with published potential-field modelling rather than verifying real coronal magnetic fields, complex non-potential regions, or near-limb radial flux.

Read [3. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md) for the modelling assumptions.

[Download the 28-region flux scaling measurements (CSV)](../assets/flux-scaling-measurements.csv) · [4. Magnetic structure and potential fields](../POTENTIAL.md#pil-diagnostics-and-decay-index)

**References.**
- Y.-M. Wang & N. R. Sheeley Jr. (1989), [Average properties of bipolar magnetic regions during sunspot cycle 21](https://doi.org/10.1007/BF00146521), *Solar Physics* 124, 81–100.
- L. Tian, Y. Liu, & H. Wang (2003), Latitude and Magnetic Flux Dependence of the Tilt Angle of Bipolar Regions, *Solar Physics* 215(2), 281–293.
- M. G. Bobra, X. Sun, J. T. Hoeksema, et al. (2014), [The Helioseismic and Magnetic Imager (HMI) Vector Magnetic Field Pipeline: SHARPs – Space-Weather HMI Active Region Patches](https://doi.org/10.1007/s11207-014-0529-3), *Solar Physics* 289, 3549–3578.
- A. W. James, L. M. Green, G. Barnes, L. van Driel-Gesztelyi, & D. R. Williams (2024), [How does the critical torus instability height vary with the solar cycle?](https://arxiv.org/abs/2409.02695), *arXiv:2409.02695*.

Observations courtesy of NASA/SDO and the HMI science team.

---

[All case studies](index.md) · [← Magnetic field extrapolation: Critical height and polarity separation](modelling.md) · [Next → Scientific methods](../science/index.md)
