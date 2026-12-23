# 4. Magnetic flux, polarity separation, and critical height

**28 bipolar NOAA active regions (2012–2024)** · 28 SDO/HMI magnetograms · Active-region photospheric flux & potential-field modelling (`ssc 0.3.2.dev1`)

Bigger solar active regions carry more magnetic flux, push their opposite magnetic polarities further apart, and arch higher into the corona before the overlying magnetic field gives way. Together, those two scaling laws—**magnetic flux versus polarity separation** ($\Phi$–$d$) and **critical height versus magnetic flux** ($h_{1.5}$–$\Phi$)—explain why the Sun’s average torus-instability height rises and falls with the 11-year solar cycle ([James et al. 2024](https://arxiv.org/abs/2409.02695)).

Using the same 28 independent bipolar active regions from [Case Study 3](modelling.md), we tested SSC’s native photospheric active-region magnetic flux (`magnetic_structure.active_unsigned_flux_mx` in `ssc 0.3.2.dev1`) against two independent benchmarks:

1. **HMI vector-magnetogram SHARP `USFLUX`** ([Bobra et al. 2014](https://doi.org/10.1007/s11207-014-0529-3))—an independent flux product derived from 12-minute vector magnetograms rather than 45-second line-of-sight maps.
2. **Published active-region scaling laws** for $\Phi$–$d$ ([Wang & Sheeley 1989](https://doi.org/10.1007/BF00146521); Tian, Liu & Wang 2003; [James et al. 2024](https://arxiv.org/abs/2409.02695)) and $h_{1.5}$–$\Phi$ ([James et al. 2024](https://arxiv.org/abs/2409.02695)).

Read [2. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md) and [3. Area, coordinates, and magnetic flux](../science/measurements.md#from-the-los-magnetogram-to-flux) before interpreting these results.

## Separating active-region flux from quiet-Sun background

Before testing any scaling law, we compared SSC’s radial-approximation flux directly against HMI’s official vector-magnetogram keyword `USFLUX` (`hmi.sharp_720s`) across all 28 active regions.

That check highlights why `ssc 0.3.2.dev1` separates **active-region photospheric flux** from **unthresholded full-box column flux**:

- **`potential_field.unsigned_flux_mx` (`feature="region"`):** integrates $|B_z|$ across the entire rectangular HARP bounding box with no threshold so the same fixed column can be tracked upward into the corona. At $h = 0$, weak quiet-Sun network and magnetogram noise across that rectangle add a nearly uniform **~18 G** per square megametre, inflating the box total by a **median factor of 1.87×** above SHARP `USFLUX` (range `1.23–4.38×`; 42% median quiet-Sun share, reaching 83% in diffuse `NOAA 13479`).
- **`magnetic_structure.active_unsigned_flux_mx` (new in `ssc 0.3.2.dev1`):** integrates unsmoothed photospheric $B_z$ strictly inside SSC’s mesoscale active-flux mask ($|B_{\mathrm{smooth}}| \ge 100\,\mathrm{G}$ after $\sigma = 5\,\mathrm{Mm}$ Gaussian smoothing)—the same mask used for `polarity_separation_mm`, `tilt_deg`, and active PILs. That removes the quiet-Sun floor and matches **independent HMI vector SHARP `USFLUX` to within 3.4%** (median ratio **0.97×**, range `0.75–1.66×`, linear **$r = 0.98$**, RMSD `0.084 dex`).

![Native SSC active_unsigned_flux_mx matches independent HMI vector SHARP USFLUX to within 3.4% (median 0.97x, r = 0.98), whereas unthresholded ROI potential_field.unsigned_flux_mx sits 1.87x higher.](../assets/flux-vs-sharp.svg)

*Figure 1. Independent cross-check against HMI vector-magnetogram SHARP `USFLUX` across all 28 bipolar active regions. Filled navy circles show native `ssc 0.3.2.dev1` `magnetic_structure.active_unsigned_flux_mx` (median `0.97×`, $r = 0.98$); open orange circles show unthresholded rectangular-ROI `potential_field.unsigned_flux_mx` at $h = 0$ (median `1.87×`, up to `4.4×` on `NOAA 13479`).*

```python
cfg = ssc.PotentialField(heights_mm=(0.0,), targets=("region",), device="cpu")
tables, _, _ = ssc.atmosphere.solve(group, cfg)
ms = tables["magnetic_structure"][0]
phi_tot = ms["active_unsigned_flux_mx"]   # |Phi+| + |Phi-| (matches SHARP USFLUX)
phi_bar = 0.5 * phi_tot                   # single-polarity mean flux (matches James et al. 2024)
```

**Watch the factor-of-2 flux convention.** SSC (`active_unsigned_flux_mx`) and JSOC SHARP (`USFLUX`) report **total unsigned flux**, $\Phi_{\mathrm{tot}} = |\Phi_+| + |\Phi_-|$. Wang & Sheeley (1989), Tian et al. (2003), and James et al. (2024) report **single-polarity mean flux**, $\bar{\Phi} = (|\Phi_+| + |\Phi_-|)/2 = \Phi_{\mathrm{tot}}/2$, because each emerged magnetic loop crosses the solar surface twice. Figures 2 and 3 use $\bar{\Phi}$ so every prefactor is directly comparable.

## Wider polarity separations carry more magnetic flux

Across three solar cycles, [James et al. (2024)](https://arxiv.org/abs/2409.02695) fitted $\bar{\Phi} = 3.27 \times 10^{19}\,d^{1.14}$ ($r = 0.57$) for 17,425 NOAA active-region magnetograms and $1.97 \times 10^{19}\,d^{1.23}$ ($r = 0.60$) across all 21,584 active and ephemeral patches—closely matching Tian, Liu & Wang (2003)’s $\bar{\Phi} \propto d^{1.15}$ for bipolar sunspot regions and Wang & Sheeley (1989)’s $\bar{\Phi} \propto d^{1.3}$ across broader bipolar regions.

![Native SSC single-polarity active flux scales with polarity separation as d^0.96 within the planar limit (r = 0.65), following James et al. (2024).](../assets/flux-vs-separation.svg)

*Figure 2. Single-polarity mean active flux $\bar{\Phi} = \text{active\_unsigned\_flux\_mx} / 2$ versus SSC photospheric polarity separation $d$. Filled navy circles lie within SSC’s planar curvature limit ($h_{1.5} < 69.6\,\mathrm{Mm}$, $n = 25$); open circles mark the three regions at or above it. Subtle grey diamonds show how unthresholded rectangular-ROI flux shifts upward (`1.46×` median above James et al. 2024) as box area grows.*

Within SSC’s planar modelling limit ($h_{1.5} < 69.6\,\mathrm{Mm}$, $n = 25$), native SSC measurements follow **$\bar{\Phi} \propto d^{0.96 \pm 0.23}$** ($r = 0.65$, $p = 4.0 \times 10^{-4}$, median **0.88×** James et al. 2024’s NOAA relation, RMSD `0.259 dex`)—virtually identical to independent SHARP `USFLUX / 2` on the same 25 regions ($d^{0.96 \pm 0.25}$, $r = 0.62$, RMSD `0.282 dex`).

Across all 28 regions, the two decaying, dispersed regions (`NOAA 13134` and `NOAA 13479`, which retain wide polarity separations after much of their magnetic flux has faded) flatten the slope to **$0.76 \pm 0.25$** ($r = 0.51$; SHARP gives $0.80 \pm 0.27$, $r = 0.50$). Excluding only those two decaying regions ($n = 26$) yields **$\bar{\Phi} \propto d^{1.02 \pm 0.21}$** ($r = 0.70$, within `0.6σ` of James et al. 2024’s `1.14` and Tian et al. 2003’s `1.15`).

## More magnetic flux pushes the critical height higher

Combining $\bar{\Phi}(d)$ with $h_{1.5} \approx d / 2$ links an active region’s photospheric magnetic flux directly to its coronal torus-instability height. Across 21,584 magnetograms, [James et al. (2024)](https://arxiv.org/abs/2409.02695) fitted:

$$
h_c = 6.5 \times 10^{-6}\,\bar{\Phi}^{0.31}\,\mathrm{Mm} \qquad (r = 0.74).
$$

![Native SSC critical heights scale with active magnetic flux as Phi^0.34 within the planar limit (r = 0.66, RMSD 9.8 Mm), closely matching James et al. (2024)'s Phi^0.31 law.](../assets/critical-height-vs-flux.svg)

*Figure 3. Native SSC `h15_mm` versus single-polarity active magnetic flux $\bar{\Phi} = \text{active\_unsigned\_flux\_mx} / 2$. Filled navy circles lie within SSC’s planar curvature limit ($n = 25$), yielding $h_{1.5} \propto \bar{\Phi}^{0.34 \pm 0.08}$ ($r = 0.66$); open circles mark the three regions at or above `69.6 Mm`.*

Within SSC’s planar curvature limit ($n = 25$), native SSC `h15_mm` scales as **$h_{1.5} \propto \bar{\Phi}^{0.34 \pm 0.08}$** ($r = 0.66$, $p = 3.1 \times 10^{-4}$, RMSD **9.8 Mm** / `0.126 dex`, mean bias **+3.3 Mm** relative to James et al. 2024)—agreeing with the published `0.31` exponent within `0.35σ` and matching independent SHARP `USFLUX / 2` ($0.28 \pm 0.08$, $r = 0.58$, RMSD `10.3 Mm`).

Above the planar limit, decaying `NOAA 13134` (`83.1 Mm`) and `NOAA 13479` (`96.9 Mm`) sit in the upper-left corner with weak active flux (`< 10²¹ Mx`) and high critical heights—reproducing the exact low-flux, quiet-Sun-like outlier population James et al. (2024) documented in their much larger sample. Including those two outliers pulls the 28-region slope down to $0.19 \pm 0.11$ ($r = 0.32$; SHARP gives $0.16 \pm 0.11$, $r = 0.29$).

## What this sanity check verifies

Native `ssc 0.3.2.dev1` photospheric active-region flux diagnostics (`active_positive_flux_mx`, `active_negative_flux_mx`, `active_signed_flux_mx`, and `active_unsigned_flux_mx` in `magnetic_structure`) pass two complementary checks across 28 independent bipolar active regions within $30^\circ$ of disc centre:

- **Independent cross-instrument parity:** SSC’s radial approximation from 45-second line-of-sight HMI magnetograms reproduces 12-minute HMI vector-magnetogram SHARP `USFLUX` to **3.4%** (median `0.97×`, $r = 0.98$, RMSD `0.084 dex`), while an analytic buried-bipole unit test confirms that quiet-Sun noise leaves `active_unsigned_flux_mx` invariant within 2%.
- **Empirical scaling-law consistency:** Combining native `active_unsigned_flux_mx`, `polarity_separation_mm`, and `h15_mm` reproduces both the $\Phi$–$d$ and $h_{1.5}$–$\Phi$ scaling laws of James et al. (2024) within SSC’s planar modelling range—and even recovers the same decaying, weak-flux outlier behaviour above it.

**What this comparison does not establish.** This check covers 28 relatively simple bipolar active regions within $30^\circ$ of disc centre. It does not validate SSC’s radial-field approximation near the solar limb (where horizontal fields and projection foreshortening grow), complex multipolar active regions, or U-Net spot-mask fluxes in `catalog.csv` (`catalog.unsigned_flux_mx`, which exclude surrounding plage). Use `magnetic_structure.active_unsigned_flux_mx`—not unthresholded `potential_field.unsigned_flux_mx`—when comparing photospheric active-region flux against SHARP or published scaling laws.

[Download the 28-region flux scaling measurements (CSV)](../assets/flux-scaling-measurements.csv) · [4. Magnetic structure and potential fields](../POTENTIAL.md#pil-diagnostics-and-decay-index)

**References.**
- Y.-M. Wang & N. R. Sheeley Jr. (1989), [Average properties of bipolar magnetic regions during sunspot cycle 21](https://doi.org/10.1007/BF00146521), *Solar Physics* 124, 81–100.
- L. Tian, Y. Liu, & H. Wang (2003), Latitude and Magnetic Flux Dependence of the Tilt Angle of Bipolar Regions, *Solar Physics* 215(2), 281–293.
- M. G. Bobra, X. Sun, J. T. Hoeksema, et al. (2014), [The Helioseismic and Magnetic Imager (HMI) Vector Magnetic Field Pipeline: SHARPs – Space-Weather HMI Active Region Patches](https://doi.org/10.1007/s11207-014-0529-3), *Solar Physics* 289, 3549–3578.
- A. W. James, L. M. Green, G. Barnes, L. van Driel-Gesztelyi, & D. R. Williams (2024), [How does the critical torus instability height vary with the solar cycle?](https://arxiv.org/abs/2409.02695), *arXiv:2409.02695*.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Critical height and polarity separation](modelling.md) · [Next → Scientific methods](../science/index.md)
