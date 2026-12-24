# 5. Sunspot magnetic flux and brightness

**May 2010 – December 2025 (Solar Cycles 24 & 25)** · 27 full-SSC U-Net snapshots (`466` whole spots across `66` unique NOAA active regions; `399` disc-interior spots with $\mu \ge 0.5$) + 212 Tier-1 HARP snapshots (`725` HARPs within $|\mathrm{lon}| \le 60^\circ$) · `ssc 0.3.2.dev1`

**SSC parameters evaluated:** `area_msh`, `area_km2`, `diameter_km`, `mu`, `unsigned_flux_mx`, `positive_flux_mx`, `negative_flux_mx`, `flux_imbalance`, `min`, `mean`, `background_intensity`, `intensity_contrast`.

In the figures and text, r denotes the Pearson correlation coefficient and ρ the Spearman rank correlation coefficient, where used.

Do larger sunspots contain more magnetic flux? Are they darker? Using the archive from [Case Study 1](solar-cycles.md), we compare these relationships with published findings.

## Do larger spots contain more magnetic flux?

![Spot unsigned magnetic flux against area and mean estimated radial field against viewing cosine.](../assets/spot-scaling-flux-area.svg)

*Figure 1. Left: 399 disc-interior spots ($\mu \ge 0.5$), with SSC's power-law fit and the published relation of Muñoz-Jaramillo et al. (2015). Right: Effective mean radial field in 55 mature spots above 20 MSH.*

SSC finds an almost linear flux–area relationship,

$$
\Phi = (2.68 \pm 0.06) \times 10^{19} S^{0.998 \pm 0.010}\,\mathrm{Mx},
$$

where $S$ is area in MSH ($r = 0.980$). [Muñoz-Jaramillo et al. (2015)](https://doi.org/10.1088/0004-637X/800/1/48) report a similar exponent of 0.98, but a lower prefactor (1.95 × 10¹⁹). Part of the strong association is expected: flux is integrated over the measured area. This is a joint physical consistency check, not an independent accuracy test of either quantity. The median effective field over the 399 spots is 980 G (IQR 825–1,068 G). Multiplying SSC’s flux by the viewing cosine as a LOS proxy reduces the fitted prefactor to 2.18 × 10¹⁹; the effect is illustrative, not a calibration.

The right panel is particularly useful. The median estimated radial field of mature spots rises from **711 G near disc centre to about 1,010 G near $\mu = 0.6$** ($\rho = -0.63$). This is consistent with a limitation of the line-of-sight radial approximation $B_z \approx B_{\mathrm{LOS}}/\mu$, especially for inclined penumbral fields. Prefer near-disc-centre measurements ($\mu \ge 0.8$) for spot-mask radial flux comparisons.

The unsigned flux equals positive flux plus the magnitude of negative flux to machine precision in the 466 spots. This is an internal arithmetic check. Some 94.7% of disc-interior spots are strongly unipolar ($|\text{flux imbalance}| > 0.8$), as expected for individual spots.

## Are larger and more magnetic spots darker?

![Minimum relative continuum intensity against magnetic flux and equivalent diameter, with published comparison and cycle colours.](../assets/spot-scaling-darkness.svg)

*Figure 2. Left: Minimum intensity relative to quiet Sun versus flux; the orange SSC fit uses 55 mature spots (at least 20 MSH). Right: Intensity against equivalent diameter, coloured by solar cycle.*

Larger and more strongly magnetised spots tend to be darker. Across 399 spots, minimum relative intensity has Spearman correlations of −0.84 with flux and −0.81 with size. Median intensity falls from 0.602 below 20 MSH to 0.164 above 100 MSH. The darkest spot in this sample reaches 0.055 of the quiet-Sun intensity.

For mature spots, the fitted brightness–flux exponent is **−0.396 ± 0.042**, compared with **−0.586 ± 0.017** in [Kiess et al. (2014)](https://doi.org/10.1051/0004-6361/201321119). SSC captures the direction of the relation, but the exponents differ substantially. Spot selection, multi-umbra morphology, magnetic-field products and the radial approximation are possible contributors; this comparison does not isolate them. The minimum intensity is also sensitive to resolution and the number of pixels sampled. The equivalent-diameter fit has exponent −0.73 ± 0.08; mean relative intensity has a weaker association with area ($\rho = -0.329$).

For mature spots, the cycle medians (0.250 and 0.241; 20 and 35 spots) are similar ($p = 0.95$). There is no detected cycle difference here, rather than proof of invariance.

## What we learn

The sample shows broad flux–area and brightness–size relationships, but brightness–flux exponents differ from the published comparison. Estimated radial fields also become increasingly viewing-angle dependent away from disc centre. See [Case Study 6](spot-geometry.md) for the corresponding shape and geometry checks.

[Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv) · [Download the 212-rotation region table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- S. K. Mathew, V. Martínez Pillet, S. K. Solanki, & N. A. Krivova (2007), [Properties of sunspots in cycle 23. I. Dependence of brightness on sunspot size and cycle phase](https://arxiv.org/abs/astro-ph/0701401), *A&A* 465, 291–304.
- C. Kiess, R. Rezaei, & W. Schmidt (2014), [Properties of sunspot umbrae observed in cycle 24](https://doi.org/10.1051/0004-6361/201321119), *A&A* 565, A52.
- A. G. Tlatov & A. A. Pevtsov (2014), Bimodal Distribution of Magnetic Fields and Areas of Sunspots, *Solar Physics* 289, 1143–1152.
- A. Muñoz-Jaramillo, R. R. Senkpeil, J. C. Windmueller, et al. (2015), [Small-scale and Global Dynamos and the Area and Flux Distributions of Active Regions, Sunspot Groups, and Sunspots](https://doi.org/10.1088/0004-637X/800/1/48), *ApJ* 800, 48.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Magnetic evolution of NOAA 13354](noaa-13354.md) · [Next → Sunspot shape and viewing geometry](spot-geometry.md)
