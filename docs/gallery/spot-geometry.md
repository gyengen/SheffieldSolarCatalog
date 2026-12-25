# 6. Sunspot shape and viewing geometry

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 27 U-Net sunspot snapshots (466 whole spots across 66 NOAA active regions; 399 disc-interior spots with $\mu \ge 0.5$) + 212 active-region snapshots (725 HARPs within 60° of central meridian) · `ssc 0.3.2.dev1`
>
> **SSC parameters evaluated:** `n_pixels`, `perimeter_px`, `area_msh`, `circularity`, `solidity`, `convexity`, `eccentricity`, `mu`, `lcm_deg`, `magnetic_structure.longitude_deg`, `umbra_count`, `centroid_offset_px`.

How does a sunspot's measured shape change with size, and does foreshortening towards the solar limb behave as geometry predicts? Using the active-region and U-Net sunspot observations from [Case Study 1](solar-cycles.md) and [Case Study 11](umbra-fraction.md), we check SSC's shape descriptors, group structure, and centre-to-limb geometry.

## Spot irregularity, perimeter–area scaling, and dominant spots

![Perimeter–area scaling, size-binned shape indices, and largest-spot area fraction.](../assets/spot-scaling-morphology.svg)

*Figure 1. Left: Perimeter against pixel area for 162 well-resolved spots (at least 50 pixels). Centre: Median circularity, solidity, and convexity grouped by spot size. Right: Share of group area held by the largest spot across 26 multi-spot groups (at least 30 MSH).*

For smooth, geometrically similar circles, perimeter scales as the square root of area ($P \propto A^{1/2}$). Because larger sunspots develop more irregular, filamented boundaries, their perimeter grows slightly faster, $P \propto A^{D_{\mathrm{PA}}/2}$ with $D_{\mathrm{PA}} > 1$. Across 162 resolved spots, SSC measures **$D_{\mathrm{PA}} = 1.145 \pm 0.019$**, consistent with earlier perimeter–area studies of solar magnetic features ([Meunier 1999](https://doi.org/10.1086/307050); [Criscuoli et al. 2007](https://doi.org/10.1051/0004-6361:20065951)). Larger spots also become less regular in all three shape indices (`circularity`, `solidity`, and `convexity`) and show larger offsets between their geometric and flux-weighted magnetic centres (`centroid_offset_px`, Spearman rank correlation $\rho = +0.856$).

Within multi-spot groups (at least 30 MSH, 26 groups), the single largest spot accounts for a median **58.9%** of the total group area (IQR 45.2–88.2%), closely matching the 59% Debrecen median reported by [Mandal et al. (2021)](https://arxiv.org/abs/2104.03534). The number of resolved umbrae also rises with group area ($N_{\mathrm{umbrae}} \propto A^{0.51 \pm 0.19}$ across 31 groups). [Case Study 7](morphology.md) tests SSC's shape descriptors directly against NOAA's visual penumbral classes.

## Centre-to-limb area, ellipse foreshortening, and east–west symmetry

![Corrected area and image-plane eccentricity against viewing cosine, alongside east–west counts.](../assets/spot-scaling-geometry.svg)

*Figure 2. Left: Projection-corrected spot area versus viewing cosine $\mu$, highlighting spots above 5 MSH. Centre: Image-plane eccentricity of 71 mature spots (above 20 MSH) compared with the $e = \sqrt{1-\mu^2}$ curve of an ideal circular spot. Right: East–west active-region and spot counts within 60° of central meridian.*

As a sunspot rotates towards the solar limb, projection compresses its radial width by the viewing cosine $\mu = \cos\theta$. If SSC's spherical area correction and ellipse fitting work consistently, three geometric patterns should hold across the disc:

- **De-projected spot area stays flat with $\mu$:** Across 120 spots above 5 MSH within $\mu \ge 0.5$, corrected area shows no detectable trend with viewing cosine (Spearman rank correlation $\rho = -0.039$, $p = 0.67$). Below 5 MSH, finite pixel resolution makes tiny pores harder to detect near the limb.
- **Apparent eccentricity rises towards the limb:** An intrinsically circular spot projects into an ellipse of eccentricity $e = \sqrt{1 - \mu^2}$. Across 71 spots above 20 MSH, SSC's measured eccentricity increases towards the limb as expected (Spearman rank correlation $\rho = -0.50$), reaching a near-limb median of **0.906** at $\mu < 0.5$ versus **0.923** for the circular reference (with wide intrinsic scatter near disc centre).
- **East and west counts are balanced:** Within 60° of central meridian, eastern and western counts show no statistically significant asymmetry (381 vs. 344 HARPs; 191 vs. 211 spots).

## What we learn

SSC's shape descriptors capture the growing irregularity of larger spots, group dominance matches published Debrecen statistics, and centre-to-limb area and eccentricity follow the expected spherical projection trends. Because these are cross-sectional population checks rather than tracks of individual spots crossing the disc, they verify broad geometric consistency rather than individual mask accuracy. The [morphology study](morphology.md) compares these descriptors directly with NOAA operational classifications.

[Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv) · [Download the 212-rotation region table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- E. W. Maunder (1907), *MNRAS* 67, 451.
- N. Meunier (1999), [Fractal Analysis of Michelson Doppler Imager Magnetograms](https://doi.org/10.1086/307050), *ApJ* 515, 801–811.
- S. Criscuoli, M. P. Rast, I. Ermolli, & M. Centrone (2007), [On the reliability of the fractal dimension measure of solar magnetic features and on its variation with solar cycle](https://doi.org/10.1051/0004-6361:20065951), *A&A* 461, 331–341.
- S. Mandal, N. A. Krivova, R. H. Cameron, & S. K. Solanki (2021), [On the size distribution of spots within sunspot groups](https://arxiv.org/abs/2104.03534), *A&A* 652, A96.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Sunspot magnetic flux and brightness](spot-scaling.md) · [Next → Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation](morphology.md)
