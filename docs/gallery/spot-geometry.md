# 6. Sunspot shape and viewing geometry

**May 2010 – December 2025 (Solar Cycles 24 & 25)** · 27 full-SSC U-Net snapshots (`466` whole spots across `66` unique NOAA active regions; `399` disc-interior spots with $\mu \ge 0.5$) + 212 Tier-1 HARP snapshots (`725` HARPs within 60° of central meridian) · `ssc 0.3.2.dev1`

**SSC parameters evaluated:** `n_pixels`, `perimeter_px`, `area_msh`, `circularity`, `solidity`, `convexity`, `eccentricity`, `mu`, `lcm_deg`, `magnetic_structure.longitude_deg`, `umbra_count`, `centroid_offset_px` (exploratory for centroid offset).

In the figures and text, r denotes the Pearson correlation coefficient and ρ the Spearman rank correlation coefficient, where used.

How does a sunspot’s measured shape change with size and viewing position? We use the observations from [Case Study 1](solar-cycles.md) to explore shape, group structure and foreshortening.

## Morphology, perimeter–area fractal scaling, and within-group dominance

![Perimeter–area scaling, size-binned shape indices, and largest-spot area fraction.](../assets/spot-scaling-morphology.svg)

*Figure 1. Left: Crofton perimeter against pixel count for 162 resolved spots (at least 50 pixels). Centre: Median circularity, solidity and convexity by size. Right: The largest-spot fraction in 26 multi-spot groups of at least 30 MSH.*

Perimeter grows somewhat faster than for geometrically similar circles ($P \propto A^{D_{\mathrm{PA}}/2}$, $D_{\mathrm{PA}} = 1.145 \pm 0.019$). Larger spots also tend to have lower shape indices and larger geometric-to-magnetic centroid offsets (Spearman $\rho = +0.856$). Resolution, pixel size and projection affect these measurements; the ensemble exponent is not a fractal-dimension measurement of each boundary.

The largest spot occupies a median **0.589** of group area, remarkably close to the Debrecen median of 0.59 reported by [Mandal et al. (2021)](https://arxiv.org/abs/2104.03534). The SSC distribution is broad (IQR 0.452–0.882), and the sample contains only 26 groups. Umbra count increases with group area (exponent $0.51 \pm 0.19$, 31 groups), consistent with the direction of the published relationship.

[Case Study 7](morphology.md) examines morphology more directly against operational penumbral classes.

## Centre-to-limb area, ellipse projection, and east–west counts

![Corrected area and image-plane eccentricity against viewing cosine, alongside east–west counts.](../assets/spot-scaling-geometry.svg)

*Figure 2. Left: Corrected areas and viewing cosine, highlighting spots above 5 MSH. Centre: Eccentricity of 71 spots above 20 MSH and the projection of an ideal circular spot. Right: East–west distribution inside 60° of central meridian.*

Foreshortening reduces the radial extent of features towards the limb. For an intrinsically circular spot in the local tangent-plane approximation, image-plane eccentricity follows $e = \sqrt{1-\mu^2}$; intrinsically elongated spots need not follow this curve.

- For the 120 detected spots above 5 MSH and $\mu \ge 0.5$, corrected area has no detected monotonic dependence on $\mu$ ($\rho = -0.039$, $p = 0.67$). Smaller features are more sensitive to detection and pixel sampling. The 5 MSH cut is a practical sample restriction, not a proven completeness threshold.
- Eccentricity tends to increase towards the limb ($\rho = -0.50$). Median eccentricity is 0.906 at $\mu < 0.5$, compared with 0.923 for the circular reference. Individual differences are large, particularly near disc centre where intrinsic shapes dominate.
- East–west counts (381 vs. 344 HARPs; 191 vs. 211 spots) show no statistically significant asymmetry in this sample.

These are checks for obvious population-level geometry problems. A cross-sectional sample cannot demonstrate that the corrected area of an individual spot stays constant as it crosses the disc.

## What we learn

The shape descriptors vary with size and viewing angle. The ensemble perimeter–area relation and the eccentricity trend provide useful checks, not guarantees of individual shape or area accuracy. The [morphology study](morphology.md) compares these descriptors with operational classifications.

[Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv) · [Download the 212-rotation region table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- E. W. Maunder (1907), *MNRAS* 67, 451.
- N. Meunier (1999), [Fractal Analysis of Michelson Doppler Imager Magnetograms](https://doi.org/10.1086/307050), *ApJ* 515, 801–811.
- S. Criscuoli, M. P. Rast, I. Ermolli, & M. Centrone (2007), [On the reliability of the fractal dimension measure of solar magnetic features and on its variation with solar cycle](https://doi.org/10.1051/0004-6361:20065951), *A&A* 461, 331–341.
- S. Mandal, N. A. Krivova, R. H. Cameron, & S. K. Solanki (2021), [On the size distribution of spots within sunspot groups](https://arxiv.org/abs/2104.03534), *A&A* 652, A96.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Sunspot magnetic flux and brightness](spot-scaling.md) · [Next → Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation](morphology.md)
