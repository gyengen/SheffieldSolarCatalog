# 7. Sunspot magnetic flux and brightness

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 27 full-SSC U-Net snapshots (`466` whole spots across `66` unique NOAA active regions; `399` disc-interior spots with $\mu \ge 0.5$) · `ssc 0.3.2.dev1`
>
> **SSC parameters evaluated:** `area_msh`, `area_km2`, `diameter_km`, `mu`, `unsigned_flux_mx`, `positive_flux_mx`, `negative_flux_mx`, `flux_imbalance`, `min`, `mean`, `background_intensity`, `intensity_contrast`.
>
> **Status:** SSC spot-mask magnetic fluxes are derived from co-aligned HMI line-of-sight magnetograms under the radial-field approximation (`mu >= 0.8` recommended; see [Known issues](../KNOWN_ISSUES.md#geometry-and-magnetic-field-conventions)).

Do larger sunspots contain more magnetic flux, and are their cores darker? Across 399 disc-interior sunspots (viewing cosine $\mu \ge 0.5$) from the 216-day U-Net catalogue, we compare SSC's flux, area, and continuum brightness measurements with published sunspot scaling laws.

## Do larger spots contain more magnetic flux?

![Spot unsigned magnetic flux against area and mean estimated radial field against viewing cosine.](../assets/spot-scaling-flux-area.svg)

*Figure 1. Left: Unsigned magnetic flux versus projection-corrected area for 399 disc-interior spots ($\mu \ge 0.5$), comparing SSC's power-law fit with Muñoz-Jaramillo et al. (2015). Right: Effective mean radial field ($\Phi / A$) against viewing cosine $\mu$ for 55 mature spots above 20 MSH.*

SSC finds an almost linear flux–area scaling across the 399 spots,

$$
\Phi = (2.68 \pm 0.06) \times 10^{19} S^{0.998 \pm 0.010}\,\mathrm{Mx},
$$

where $S$ is spot area in MSH (Pearson correlation $r = 0.980$). The near-unit exponent matches [Muñoz-Jaramillo et al. (2015)](https://doi.org/10.1088/0004-637X/800/1/48) (exponent 0.98; see also Tlatov & Pevtsov 2014), while SSC's prefactor is higher than their $1.95 \times 10^{19}$, corresponding to a median effective field of 980 G (IQR 825–1,068 G). Individual spots are also strongly unipolar as expected: 94.7% have $|\text{flux imbalance}| > 0.8$.

The right panel explains why SSC's effective field sits higher away from disc centre. For mature spots above 20 MSH, the median estimated radial field rises from **711 G near disc centre to about 1,010 G near $\mu = 0.6$** (Spearman rank correlation $\rho = -0.63$). This is a known geometric effect of estimating the radial field from a line-of-sight magnetogram via $B_{r,\mathrm{est}} = B_{\mathrm{LOS}}/p$ (where $p$ is the pixel-wise parallel-ray cosine, close to the feature centroid viewing cosine $\mu$), which over-corrects inclined penumbral fields towards the limb. For quantitative spot-mask radial flux comparisons, stick close to disc centre ($\mu \ge 0.8$).

## Are larger and more magnetic spots darker?

![Minimum relative continuum intensity against magnetic flux and equivalent diameter, with published comparison and cycle colours.](../assets/spot-scaling-darkness.svg)

*Figure 2. Left: Minimum continuum intensity relative to the local quiet Sun versus unsigned magnetic flux, showing SSC's power-law fit to 55 mature spots (at least 20 MSH) alongside Kiess et al. (2014). Right: Minimum relative intensity versus equivalent circular diameter, coloured by solar cycle.*

Stronger magnetic fields suppress convection more effectively, so larger and more strongly magnetised spots should have darker umbral cores ([Mathew et al. 2007](https://arxiv.org/abs/astro-ph/0701401)). SSC reproduces this darkening clearly across the 399 spots: minimum relative intensity has Spearman rank correlations of −0.84 with magnetic flux and −0.81 with spot size, with median core intensity dropping from 0.602 for small spots (< 20 MSH) to 0.164 above 100 MSH (and down to 0.055 of the quiet-Sun level in the darkest spot). Mean spot intensity also darkens with area, though more weakly (Spearman rank correlation $\rho = -0.329$).

Quantitatively, SSC's brightness–flux slope for mature spots is **−0.396 ± 0.042**, shallower than the **−0.586 ± 0.017** reported by [Kiess et al. (2014)](https://doi.org/10.1051/0004-6361/201321119) (the equivalent-diameter slope is −0.73 ± 0.08). Differences in sample selection, multi-umbra spots, magnetogram products, and the $B_{\mathrm{LOS}}/p$ radial approximation can all shift this exponent. Between Cycles 24 and 25, mature-spot core brightness shows no significant difference in this sample (medians 0.250 vs. 0.241 across 20 and 35 spots, $p = 0.95$).

## What we learn

SSC recovers the expected flux–area linearity and umbral core darkening across two solar cycles, while revealing two practical limitations: the line-of-sight radial approximation inflates spot-mask fields towards the limb, and the fitted brightness–flux exponent is shallower than in Kiess et al. (2014). Because flux is integrated over the measured spot area, these population trends test physical consistency rather than proving absolute accuracy of individual spot measurements.

[Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv)

**References.**
- S. K. Mathew, V. Martínez Pillet, S. K. Solanki, & N. A. Krivova (2007), [Properties of sunspots in cycle 23. I. Dependence of brightness on sunspot size and cycle phase](https://arxiv.org/abs/astro-ph/0701401), *A&A* 465, 291–304.
- C. Kiess, R. Rezaei, & W. Schmidt (2014), [Properties of sunspot umbrae observed in cycle 24](https://doi.org/10.1051/0004-6361/201321119), *A&A* 565, A52.
- A. G. Tlatov & A. A. Pevtsov (2014), Bimodal Distribution of Magnetic Fields and Areas of Sunspots, *Solar Physics* 289, 1143–1152.
- A. Muñoz-Jaramillo, R. R. Senkpeil, J. C. Windmueller, et al. (2015), [Small-scale and Global Dynamos and the Area and Flux Distributions of Active Regions, Sunspot Groups, and Sunspots](https://doi.org/10.1088/0004-637X/800/1/48), *ApJ* 800, 48.

Observations courtesy of NASA/SDO and the HMI science team.

---

[All case studies](index.md) · [← Umbra-to-whole-spot ratio across Cycles 24 & 25](umbra-fraction.md) · [Next → Sunspot shape and viewing geometry](spot-geometry.md)
