# 7. Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 53 pre-registered 108-day full-disc SDO/HMI snapshots (`47` active, `5` spotless discs, `1` missing HARP; `1,202` whole spots across `155` detected active-region groups; **`143` unique NOAA active regions** matched to independent daily NOAA/SWPC Solar Region Summaries, **`106`** within $\mu \ge 0.5$) · `ssc 0.4.0.dev1` (`Schema 2.5`)
>
> **SSC parameters evaluated:** `circularity`, `solidity`, `convexity`, `orientation_deg`.

Can simple shape descriptors capture the difference between a symmetric sunspot and an irregular, multi-lobed one? And does the orientation of a spot change towards the solar limb as expected?

SSC measures four image-plane descriptors: **circularity** (area relative to perimeter squared), **solidity** (area relative to the convex hull), **convexity** (convex-hull perimeter relative to mask perimeter), and **orientation** (the major-axis angle, measured counter-clockwise from solar West towards North, modulo 180°). See the [data dictionary](../DATA_DICTIONARY.md) for precise definitions.

## Sampling, matching, and statistical procedure

We extended the archive in [Case Study 1](solar-cycles.md) to a fixed 108-day cadence: 53 scheduled snapshots, 1,202 spots and 155 detected groups. Matching the largest spot in each group to NOAA/SWPC daily classifications gave 143 unique NOAA regions, including 106 with viewing cosine $\mu \ge 0.5$. The primary mature-penumbra comparison contains 78 groups.

Because spot size and foreshortening affect shape, we compare the classes both directly and after adjustment for log area and viewing cosine. The [analysis script](../assets/morphology-analysis.py) and [full statistics](../assets/morphology-results.json) include the regression specification, robust standard errors, bootstrap intervals and alternative model checks.

## McIntosh penumbral symmetry (`p` in `Zpc`)

The second letter of the McIntosh classification describes the penumbra of the group's largest spot ([McIntosh 1990](https://doi.org/10.1007/BF00158405)). Classes x and r have absent or rudimentary penumbrae, s and h are small and large symmetric penumbrae, and a and k are their asymmetric counterparts. McIntosh's small/large boundary uses the north–south penumbral diameter of 2.5°, distinct from SSC's equivalent circular diameter. In the matched sample, the latter is typically larger for h/k than for s/a (medians 3.04° and 1.41°).

![SSC circularity, solidity and convexity by McIntosh penumbral class.](../assets/morphology-mcintosh-symmetry.svg)

*Figure 1. Shape descriptors for 106 matched disc-interior groups. Blue and orange boxes represent symmetric and asymmetric mature penumbrae, respectively. Subtitles show the adjusted mean difference in the 78 mature groups.*

The distributions overlap, especially within the small-spot classes. Nevertheless, all three indices tend to be lower for asymmetric penumbrae after adjusting for size and viewing angle.

| Descriptor | Symmetric median | Asymmetric median | Adjusted mean difference ± SE | Adjusted residual AUC |
| --- | ---: | ---: | ---: | ---: |
| Circularity | 0.714 | 0.505 | −0.155 ± 0.041 | 0.726 |
| Solidity | 0.920 | 0.879 | −0.063 ± 0.018 | 0.724 |
| Convexity | 0.896 | 0.808 | −0.090 ± 0.023 | 0.734 |

AUC values around 0.72–0.73 indicate useful but moderate separation, not a reliable classifier of individual spots. The values describe this adjusted sample, not out-of-sample predictive performance. The same direction is seen in the near-disc-centre sensitivity check ($\mu \ge 0.7$).

## Shape across Mount Wilson / Hale magnetic complexity

![Solidity versus spot area by penumbral class, and shape indices by Hale class.](../assets/morphology-area-and-hale.svg)

*Figure 2. Left: Solidity against spot area with fitted trends evaluated at fixed viewing cosine; the dotted vertical line marks an approximate equivalent-area scale associated with the McIntosh diameter threshold. Right: Median shape indices and IQRs across Hale classes.*

Solidity is less strongly size-dependent than the other two descriptors in this mature-penumbra sample. The fitted lines are separated on average, with appreciable overlap among individual spots.

When grouped by magnetic complexity, dominant spots in beta-gamma and delta-class regions tend to be more irregular than those in alpha and beta regions. For example, median circularity falls from 0.741 (alpha) to 0.159 (delta). The complex-versus-simple difference persists after adjustment for log area and viewing cosine in this sample. The categories are not a continuous scale, and the rarest categories are small: just three large symmetric penumbrae and five delta-class regions in the disc-interior comparison.

## Spherical limb-tangent alignment and sign-inversion control for `orientation_deg`

Foreshortening compresses the radial dimension of a spot near the limb. Its apparent major axis should therefore tend to align with the local limb tangent, at angle $(\theta_{\mathrm{deg}}+90^\circ)\bmod180^\circ$, where $\theta_{\mathrm{deg}}$ (`theta_deg`) is the spot's heliocentric position angle measured anticlockwise from solar west towards north. We compare the smallest axial angle between the measured major axis and that tangent (0° to 90°). Near disc centre, projection is weak and intrinsic shape becomes more important; a uniform distribution is a useful reference, not a requirement.

![Major-axis offset from the limb tangent and distributions near the limb and disc centre, including an intentionally reflected angle.](../assets/morphology-limb-orientation.svg)

*Figure 3. Left: 386 whole spots above 5 MSH, with binned medians and interquartile ranges. Right: Offset distributions near the limb, near disc centre, and for intentionally sign-reflected near-limb angles.*

| Viewing position | Spots | Median tangent offset | Within 20° |
| --- | ---: | ---: | ---: |
| Near limb ($\mu < 0.5$) | 66 | 4.6° | 90.9% |
| Near disc centre ($\mu \ge 0.85$) | 177 | 40.7° | 24.3% |

The near-limb alignment is striking. The deliberately incorrect sign convention ($180^\circ-\mathrm{orientation}$) increases the near-limb median offset from 4.6° to 32.0°. This is a useful check of the relative angle convention, not a guarantee of absolute accuracy for every mask. Scatter near disc centre is expected. In 28 tiny isotropic pores, orientation is undefined and recorded as missing.

## What we learn

SSC's shape descriptors capture meaningful differences between visually defined penumbral classes, and the orientation measurement follows the expected projection trend. The results are population-level checks, not a new McIntosh classifier or a test of flare forecasting. Daily operational NOAA classifications are not strictly simultaneous with SSC's HMI observations and may differ between observers. Tiny pores can also have circularity slightly above one because of pixel discretisation; see the [data dictionary](../DATA_DICTIONARY.md). Detailed results and the matched data are available below for further exploration.

[Download the 53-slot whole-spot table (CSV)](../assets/morphology-spots-stride4.csv) · [Download the 143-region matched NOAA SRS table (CSV)](../assets/morphology-matched-groups.csv) · [Download the full statistical results (JSON)](../assets/morphology-results.json) · [Download the reproducible analysis script (Python)](../assets/morphology-analysis.py)

**References.**
- P. S. McIntosh (1990), [The classification of sunspot groups](https://doi.org/10.1007/BF00158405), *Solar Physics* 125, 251–267.
- P. L. Bornmann & D. Shaw (1994), [Flare rates and the McIntosh active-region classifications](https://doi.org/10.1007/BF00712882), *Solar Physics* 150, 127–146.
- A. E. McCloskey, P. T. Gallagher, & D. S. Bloomfield (2016), [Flaring rates and the evolution of sunspot group McIntosh classifications](https://doi.org/10.1007/s11207-016-0933-y), *Solar Physics* 291, 1711–1738.
- J. Janssens, V. Delouille, F. Clette, & J. Andries (2025), [Solar flare rates and probabilities based on the McIntosh classification: Impacts of GOES/XRS rescaling and revisited sunspot classifications](https://doi.org/10.1051/swsc/2025007), *J. Space Weather Space Clim.* 15, 14.

Observations courtesy of NASA/SDO and the HMI science team; daily active-region classifications courtesy of NOAA/SWPC Solar Region Summaries.

[All case studies](index.md) · [← Sunspot shape and viewing geometry](spot-geometry.md) · [Next → Magnetic complexity and polarity inversion lines](magnetic-complexity.md)
