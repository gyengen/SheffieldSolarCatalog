# 6. Sunspot scaling: Magnetic flux, darkness, morphology, and foreshortening

**May 2010 – December 2025 (Solar Cycles 24 & 25)** · 27 full-SSC U-Net snapshots (`466` whole spots across `66` unique NOAA active regions; `399` disc-interior spots with $\mu \ge 0.5$) + 212 Tier-1 HARP snapshots (`725` HARPs within $|\mathrm{lon}| \le 60^\circ$) · `ssc 0.3.2.dev1`

Do larger sunspots contain more magnetic flux? Are they darker? How does their apparent shape change towards the limb? Using the same archive as [Case Study 5](solar-cycles.md), we explore these relationships and compare them with published findings. The differences are as useful as the agreements: they show how measurement definitions and viewing geometry affect SSC's outputs.

## Spot magnetic flux scales linearly with area—and reveals radial-approximation limb bias

![Spot unsigned magnetic flux against area and mean estimated radial field against viewing cosine.](../assets/spot-scaling-flux-area.svg)

*Figure 1. Left: 399 disc-interior spots ($\mu \ge 0.5$), with SSC's power-law fit and the published relation of Muñoz-Jaramillo et al. (2015). Right: Effective mean radial field in 55 mature spots above 20 MSH.*

SSC finds an almost linear flux–area relationship,

$$
\Phi = (2.68 \pm 0.06) \times 10^{19} S^{0.998 \pm 0.010}\,\mathrm{Mx},
$$

where $S$ is area in MSH ($r = 0.980$). [Muñoz-Jaramillo et al. (2015)](https://doi.org/10.1088/0004-637X/800/1/48) report a similar exponent of 0.98, but a lower prefactor (1.95 × 10¹⁹). Part of the strong association is expected: flux is integrated over the measured area. This is a joint physical consistency check, not an independent accuracy test of either quantity. The median effective field over the 399 spots is 980 G (IQR 825–1,068 G). Multiplying SSC’s flux by the viewing cosine as a LOS proxy reduces the fitted prefactor to 2.18 × 10¹⁹; the effect is illustrative, not a calibration.

The right panel is particularly useful. The median estimated radial field of mature spots rises from **711 G near disc centre to about 1,010 G near $\mu = 0.6$** ($\rho = -0.63$). This is consistent with a limitation of the line-of-sight radial approximation $B_z \approx B_{\mathrm{LOS}}/\mu$, especially for inclined penumbral fields. Prefer near-disc-centre measurements ($\mu \ge 0.8$) for spot-mask radial flux comparisons.

The unsigned flux equals positive flux plus the magnitude of negative flux to machine precision in the 466 spots. This is an internal arithmetic check. Some 94.7% of disc-interior spots are strongly unipolar ($|\text{flux imbalance}| > 0.8$), as expected for individual spots.

## Sunspot core darkness versus magnetic flux, diameter, and solar cycle

![Minimum relative continuum intensity against magnetic flux and equivalent diameter, with published comparison and cycle colours.](../assets/spot-scaling-darkness.svg)

*Figure 2. Left: Minimum intensity relative to quiet Sun versus flux; the orange SSC fit uses 55 mature spots (at least 20 MSH). Right: Intensity against equivalent diameter, coloured by solar cycle.*

Larger and more strongly magnetised spots tend to be darker. Across 399 spots, minimum relative intensity has Spearman correlations of −0.84 with flux and −0.81 with size. Median intensity falls from 0.602 below 20 MSH to 0.164 above 100 MSH. The darkest spot in this sample reaches 0.055 of the quiet-Sun intensity.

For mature spots, the fitted brightness–flux exponent is **−0.396 ± 0.042**, compared with **−0.586 ± 0.017** in [Kiess et al. (2014)](https://doi.org/10.1051/0004-6361/201321119). SSC captures the direction of the relation, but the exponents differ substantially. Spot selection, multi-umbra morphology, magnetic-field products and the radial approximation are possible contributors; this comparison does not isolate them. The minimum intensity is also sensitive to resolution and the number of pixels sampled. The equivalent-diameter fit has exponent −0.73 ± 0.08; mean relative intensity has a weaker association with area ($\rho = -0.329$).

For mature spots, the cycle medians (0.250 and 0.241; 20 and 35 spots) are similar ($p = 0.95$). There is no detected cycle difference here, rather than proof of invariance.

## Morphology, perimeter–area fractal scaling, and within-group dominance

![Perimeter–area scaling, size-binned shape indices, and largest-spot area fraction.](../assets/spot-scaling-morphology.svg)

*Figure 3. Left: Crofton perimeter against pixel count for 162 resolved spots (at least 50 pixels). Centre: Median circularity, solidity and convexity by size. Right: The largest-spot fraction in 26 multi-spot groups of at least 30 MSH.*

Perimeter grows somewhat faster than for geometrically similar circles ($P \propto A^{D_{\mathrm{PA}}/2}$, $D_{\mathrm{PA}} = 1.145 \pm 0.019$). Larger spots also tend to have lower shape indices and larger geometric-to-magnetic centroid offsets (Spearman $\rho = +0.856$). Resolution, pixel size and projection affect these measurements; the ensemble exponent is not a fractal-dimension measurement of each boundary.

The largest spot occupies a median **0.589** of group area, remarkably close to the Debrecen median of 0.59 reported by [Mandal et al. (2021)](https://arxiv.org/abs/2104.03534). The SSC distribution is broad (IQR 0.452–0.882), and the sample contains only 26 groups. Umbra count increases with group area (exponent $0.51 \pm 0.19$, 31 groups), consistent with the direction of the published relationship.

[Case Study 8](morphology.md) examines morphology more directly against operational penumbral classes.

## Centre-to-limb area, ellipse projection, and east–west counts

![Corrected area and image-plane eccentricity against viewing cosine, alongside east–west counts.](../assets/spot-scaling-geometry.svg)

*Figure 4. Left: Corrected areas and viewing cosine, highlighting spots above 5 MSH. Centre: Eccentricity of 71 spots above 20 MSH and the projection of an ideal circular spot. Right: East–west distribution inside 60° of central meridian.*

Foreshortening reduces the radial extent of features towards the limb. For an intrinsically circular spot in the local tangent-plane approximation, image-plane eccentricity follows $e = \sqrt{1-\mu^2}$; intrinsically elongated spots need not follow this curve.

- For the 120 detected spots above 5 MSH and $\mu \ge 0.5$, corrected area has no detected monotonic dependence on $\mu$ ($\rho = -0.039$, $p = 0.67$). Smaller features are more sensitive to detection and pixel sampling. The 5 MSH cut is a practical sample restriction, not a proven completeness threshold.
- Eccentricity tends to increase towards the limb ($\rho = -0.50$). Median eccentricity is 0.906 at $\mu < 0.5$, compared with 0.923 for the circular reference. Individual differences are large, particularly near disc centre where intrinsic shapes dominate.
- East–west counts (381 vs. 344 HARPs; 191 vs. 211 spots) show no statistically significant asymmetry in this sample.

These are checks for obvious population-level geometry problems. A cross-sectional sample cannot demonstrate that the corrected area of an individual spot stays constant as it crosses the disc.

## What we learn

SSC's measurements show the expected broad relationships between flux, darkness, size, shape and viewing geometry. The figures also identify a useful practical limit: estimated radial magnetic fields become increasingly viewing-angle dependent away from disc centre. The original measurements below allow readers to select their own samples and test these relationships in more detail.

[Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv) · [Download the 212-rotation region table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- E. W. Maunder (1907), *MNRAS* 67, 451.
- N. Meunier (1999), [Fractal Analysis of Michelson Doppler Imager Magnetograms](https://doi.org/10.1086/307050), *ApJ* 515, 801–811.
- S. Criscuoli, M. P. Rast, I. Ermolli, & M. Centrone (2007), [On the reliability of the fractal dimension measure of solar magnetic features and on its variation with solar cycle](https://doi.org/10.1051/0004-6361:20065951), *A&A* 461, 331–341.
- S. K. Mathew, V. Martínez Pillet, S. K. Solanki, & N. A. Krivova (2007), [Properties of sunspots in cycle 23. I. Dependence of brightness on sunspot size and cycle phase](https://arxiv.org/abs/astro-ph/0701401), *A&A* 465, 291–304.
- C. Kiess, R. Rezaei, & W. Schmidt (2014), [Properties of sunspot umbrae observed in cycle 24](https://doi.org/10.1051/0004-6361/201321119), *A&A* 565, A52.
- A. G. Tlatov & A. A. Pevtsov (2014), Bimodal Distribution of Magnetic Fields and Areas of Sunspots, *Solar Physics* 289, 1143–1152.
- A. Muñoz-Jaramillo, R. R. Senkpeil, J. C. Windmueller, et al. (2015), [Small-scale and Global Dynamos and the Area and Flux Distributions of Active Regions, Sunspot Groups, and Sunspots](https://doi.org/10.1088/0004-637X/800/1/48), *ApJ* 800, 48.
- S. Mandal, N. A. Krivova, R. H. Cameron, & S. K. Solanki (2021), [On the size distribution of spots within sunspot groups](https://arxiv.org/abs/2104.03534), *A&A* 652, A96.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Two solar cycles: Butterfly diagram, Hale’s law, and Joy’s law](solar-cycles.md) · [Next → Cross-catalogue comparison: Debrecen, NOAA/SWPC, and WDC-SILSO](cross-catalog.md)
