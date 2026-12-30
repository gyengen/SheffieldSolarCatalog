# 8. Sunspot shape and viewing geometry

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 27 U-Net sunspot snapshots (466 whole spots; 399 within viewing cosine $\mu \ge 0.5$) and 212 active-region snapshots (725 regions within 60° of central meridian) · `ssc 0.3.2.dev1`
>
> **SSC parameters evaluated:** `n_pixels`, `perimeter_px`, `area_msh`, `circularity`, `solidity`, `convexity`, `eccentricity`, `mu`, `lcm_deg`, `magnetic_structure.longitude_deg`, `umbra_count`.

Do larger sunspots have more irregular outlines, and do SSC's shape and area measurements behave as spherical projection predicts towards the solar limb? Here we check SSC's shape descriptors, sunspot-group dominance, and centre-to-limb foreshortening across two solar cycles, using $\mu = \cos\theta$ (cosine of heliocentric angle from disc centre) and areas in millionths of the solar hemisphere (MSH).

## Spot irregularity and group dominance

![Perimeter–area scaling, size-binned shape indices, and largest-spot area fraction.](../assets/spot-scaling-morphology.svg)

*Figure 1. Left: Spot perimeter against pixel area for disc-interior spots ($\mu \ge 0.5$), fitting the perimeter–area slope to 162 resolved spots of at least 50 pixels (dark blue; smaller pores in pale blue) against a smooth circle ($D = 1.00$, dashed). Centre: Median circularity, solidity, and convexity binned by whole-spot area across all 399 disc-interior spots. Right: Fraction of group area held by the largest spot across 26 multi-spot groups ($\ge 30\,\mathrm{MSH}$, $\mu \ge 0.5$), compared with the Debrecen median and interquartile range from Mandal et al. (2021).*

For geometrically similar smooth shapes, perimeter grows as the square root of area ($P \propto A^{1/2}$). Larger sunspots develop more intricate, filamented penumbral boundaries, so their perimeter grows faster: $P \propto A^{D_{\mathrm{PA}}/2}$, where $D_{\mathrm{PA}}$ is the perimeter–area fractal dimension ($D_{\mathrm{PA}} = 1$ for smooth circles). Across 162 well-resolved disc-interior spots ($\ge 50$ pixels, $\mu \ge 0.5$), SSC measures **$D_{\mathrm{PA}} = 1.145 \pm 0.019$**, consistent with earlier perimeter–area measurements of solar magnetic features ([Meunier 1999](https://doi.org/10.1086/307050); [Criscuoli et al. 2007](https://doi.org/10.1051/0004-6361:20065951)).

The three dimensionless shape indices tell the same story across all 399 disc-interior spots, declining steadily from near `1` for compact pores to lower values for large, complex spots: **circularity** ($4\pi A / P^2$, closeness to a circle; Spearman rank correlation $\rho = -0.84$), **convexity** (convex-hull perimeter divided by spot perimeter; $\rho = -0.78$), and **solidity** (spot area divided by convex-hull area; $\rho = -0.70$). On the smallest spots ($< 1\,\mathrm{MSH}$), discrete pixel-grid perimeter estimates can push circularity slightly above `1.0`.

Within multi-spot groups ($\ge 30\,\mathrm{MSH}$, $\mu \ge 0.5$, 26 groups), the single largest spot accounts for a median **58.9%** of the total group area (interquartile range 45.2–88.2%), closely matching the **59%** Debrecen median reported by [Mandal et al. (2021)](https://arxiv.org/abs/2104.03534). Including single-spot groups of at least 30 MSH (31 groups in total), the number of resolved umbrae also rises with group area ($N_{\mathrm{umbrae}} \propto A^{0.51 \pm 0.19}$), consistent with the $0.58$ exponent found by Mandal et al. (2021).

## Centre-to-limb area, ellipse foreshortening, and east–west balance

![Corrected area and image-plane eccentricity against viewing cosine, alongside east–west longitude distributions.](../assets/spot-scaling-geometry.svg)

*Figure 2. Left: Projection-corrected whole-spot area against viewing cosine $\mu = \cos\theta$ ($\mu = 1$ at disc centre, decreasing towards the limb), highlighting 154 spots above 5 MSH (blue) with their binned median (orange) and the $\mu = 0.5$ disc-interior cutoff (dashed). Centre: Image-plane ellipse eccentricity of 71 spots ($\ge 20\,\mathrm{MSH}$) against $\mu$, comparing SSC's binned median (orange) with an ideal foreshortened circle $e = \sqrt{1 - \mu^2}$ (dashed red). Right: Central-meridian distance distribution (probability density) for 725 active regions and 402 sunspots within 60° of central meridian compared with a uniform east–west distribution (dotted).*

As a sunspot rotates from disc centre ($\mu = 1$) towards the solar limb ($\mu \to 0$), foreshortening compresses its radial width by $\mu = \cos\theta$. If SSC's spherical area correction, ellipse fitting, and detection behave consistently across the disc, three geometric checks should hold:

- **De-projected area stays flat across the interior disc:** Across 120 spots above 5 MSH within $\mu \ge 0.5$, corrected area shows no statistically significant trend with $\mu$ (Spearman rank correlation $\rho = -0.039$, $p = 0.67$). Below 5 MSH, finite pixel resolution makes tiny pores harder to detect near the limb, which explains the empty lower-left corner in Figure 2 (left).
- **Apparent eccentricity rises towards the limb:** A circular spot viewed at angle $\theta$ projects onto the image plane as an ellipse of eccentricity $e = \sqrt{1 - \mu^2}$. Across 71 spots above 20 MSH, SSC's image-plane eccentricity rises as $\mu$ decreases towards the limb (Spearman rank correlation $\rho = -0.50$, $p = 9.1 \times 10^{-6}$). Near disc centre ($\mu \ge 0.8$), the median sits above the circular curve (**0.62** vs. **0.46**) because real spots are intrinsically non-circular and eccentricity is bounded below by zero. Closer to the limb ($\mu < 0.5$, 16 spots), foreshortening dominates and SSC's median eccentricity converges towards the circular expectation (**0.906** vs. **0.923**).
- **No strong artificial east–west bias:** Visual sunspot catalogues have long noted a subtle eastern excess in spot counts ([Maunder 1907](https://doi.org/10.1093/mnras/67.7.451)), making east–west balance a useful check against directional detection bias. Within 60° of central meridian, neither the 212-rotation active-region sample (381 east vs. 344 west, $p = 0.18$) nor the U-Net sunspots (191 east vs. 211 west, $p = 0.34$) shows a statistically significant east–west asymmetry.

## What we learn

SSC's shape descriptors capture the growing irregularity of larger spots, multi-spot group dominance matches published Debrecen statistics, and centre-to-limb area and ellipse eccentricity follow spherical projection geometry without a detectable east–west bias. Because these checks use cross-sectional snapshots rather than tracking individual spots across the disc, they test population-level geometric consistency rather than the accuracy of individual masks.

[Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv) · [Download the 212-rotation region table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- A. S. D. Maunder (1907), [An Apparent Influence of the Earth on the Numbers and Areas of Sun-spots in the Cycle 1889–1901](https://doi.org/10.1093/mnras/67.7.451), *MNRAS* 67(7), 451–476.
- N. Meunier (1999), [Fractal Analysis of Michelson Doppler Imager Magnetograms](https://doi.org/10.1086/307050), *ApJ* 515, 801–811.
- S. Criscuoli, M. P. Rast, I. Ermolli, & M. Centrone (2007), [On the reliability of the fractal dimension measure of solar magnetic features and on its variation with solar cycle](https://doi.org/10.1051/0004-6361:20065951), *A&A* 461, 331–341.
- S. Mandal, N. A. Krivova, R. H. Cameron, & S. K. Solanki (2021), [On the size distribution of spots within sunspot groups](https://arxiv.org/abs/2104.03534), *A&A* 652, A96.

Observations courtesy of NASA/SDO and the HMI science team.

---

[All case studies](index.md) · [← Sunspot magnetic flux and brightness](spot-scaling.md) · [Next → Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation](morphology.md)
