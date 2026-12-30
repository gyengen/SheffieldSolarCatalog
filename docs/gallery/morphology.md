# 9. Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 53 full-disc SDO/HMI U-Net snapshots at 108-day cadence (1,202 whole spots across 155 groups; 143 unique NOAA active regions matched to daily NOAA/SWPC reports, 106 with $\mu \ge 0.5$) · `ssc 0.4.0.dev1` (`Schema 2.5`)
>
> **SSC parameters evaluated:** `circularity`, `solidity`, `convexity`, `orientation_deg`.

Can simple geometric shape indices tell a round, symmetric sunspot apart from an irregular, multi-lobed one? And does a sunspot's measured major axis align with the solar limb as foreshortening predicts?

SSC measures four image-plane shape descriptors: **circularity** (how close the outline is to a circle), **solidity** (how tightly the spot fills its convex hull), **convexity** (how smooth the outline is relative to its convex hull), and **orientation** (the major-axis angle, measured anticlockwise from solar west towards north, modulo 180°). Exact formulas are in the [data dictionary](../DATA_DICTIONARY.md).

## Sample and matching

We processed 53 full-disc SDO/HMI U-Net snapshots spaced 108 days apart across 2010–2025, yielding 1,202 spots in 155 groups. Matching the largest spot in each group to NOAA/SWPC daily classifications gave 143 unique active regions, including 106 within viewing cosine $\mu \ge 0.5$ and 78 with mature penumbrae. Because spot size and viewing angle both affect shape, we compare classes both directly and after adjusting for log spot area and $\mu$ (full regression details are in the [analysis script](../assets/morphology-analysis.py) and [results JSON](../assets/morphology-results.json)).

## McIntosh penumbral symmetry (`p` in `Zpc`)

The second letter of the McIntosh classification describes the penumbra of a group's largest spot ([McIntosh 1990](https://doi.org/10.1007/BF00158405)), a scheme widely used in solar flare-rate studies ([Bornmann & Shaw 1994](https://doi.org/10.1007/BF00712882); [McCloskey, Gallagher, & Bloomfield 2016](https://doi.org/10.1007/s11207-016-0933-y); [Janssens et al. 2025](https://doi.org/10.1051/swsc/2025007)): `x` and `r` denote absent or rudimentary penumbrae, `s` and `h` denote small and large **symmetric** penumbrae, and `a` and `k` denote their **asymmetric** counterparts. McIntosh separates small from large at a 2.5° north–south penumbral diameter; SSC's equivalent circular diameter tracks that split well (medians 1.41° for `s`/`a` versus 3.04° for `h`/`k`).

![SSC circularity, solidity and convexity by McIntosh penumbral class.](../assets/morphology-mcintosh-symmetry.svg)

*Figure 1. Circularity, solidity, and convexity across McIntosh penumbral classes for 106 disc-interior groups. Blue boxes show symmetric mature penumbrae (`s`, `h`) and orange boxes show asymmetric mature penumbrae (`a`, `k`). Subtitles report the size- and viewing-angle-adjusted mean difference across the 78 mature groups.*

Although individual spots overlap across classes, all three indices are systematically lower for asymmetric penumbrae even after controlling for spot area and viewing angle:

| Descriptor | Symmetric median | Asymmetric median | Adjusted mean difference ± SE | Adjusted ROC AUC |
| --- | ---: | ---: | ---: | ---: |
| Circularity | 0.714 | 0.505 | −0.155 ± 0.041 | 0.726 |
| Solidity | 0.920 | 0.879 | −0.063 ± 0.018 | 0.724 |
| Convexity | 0.896 | 0.808 | −0.090 ± 0.023 | 0.734 |

Here the adjusted ROC AUC (area under the receiver operating characteristic curve, where 0.5 is random chance and 1.0 is perfect separation) sits around **0.72–0.73**, showing clear group-level separation rather than a sharp single-spot classifier. Restricting the sample closer to disc centre ($\mu \ge 0.7$) gives the same separation.

## Shape across Mount Wilson / Hale magnetic complexity

![Solidity versus spot area by penumbral class, and shape indices by Hale class.](../assets/morphology-area-and-hale.svg)

*Figure 2. Left: Solidity versus spot area for symmetric and asymmetric mature penumbrae, with fitted trends at fixed $\mu$ (dotted vertical line marks the approximate area corresponding to McIntosh's 2.5° diameter split). Right: Median shape indices and interquartile ranges across NOAA Hale magnetic complexity classes.*

Within mature penumbrae, **solidity** varies less with spot size than circularity or convexity, keeping symmetric and asymmetric penumbrae separated across spot sizes on average.

Grouping the dominant spots by NOAA Hale magnetic complexity shows a sharp progression towards irregular shapes in magnetically complex regions: median circularity drops from **0.741** in simple unipolar (`alpha`) spots to **0.159** in complex `delta` spots, and the difference between simple (`alpha`/`beta`) and complex (`beta-gamma`/`delta`) groups holds after adjusting for spot area and $\mu$ (note that the rarest classes contain few groups: 3 large symmetric `h` penumbrae and 5 `delta` regions).

## Limb-tangent alignment of `orientation_deg`

Near the solar limb, foreshortening flattens a spot radially, so its apparent major axis should align with the local limb tangent at $(\theta_{\mathrm{deg}}+90^\circ)\bmod180^\circ$, where $\theta_{\mathrm{deg}}$ (`theta_deg`) is the spot's heliocentric position angle measured anticlockwise from solar west towards north. We measure the smallest acute angle (0°–90°) between the spot's major axis and that limb tangent.

![Major-axis offset from the limb tangent and distributions near the limb and disc centre, including an intentionally reflected angle.](../assets/morphology-limb-orientation.svg)

*Figure 3. Left: Major-axis offset from the local limb tangent versus viewing cosine $\mu$ for 386 spots above 5 MSH, with binned medians and interquartile ranges. Right: Offset distributions near the limb ($\mu < 0.5$), near disc centre ($\mu \ge 0.85$), and for an intentionally sign-flipped orientation convention near the limb.*

| Viewing position | Spots | Median tangent offset | Within 20° |
| --- | ---: | ---: | ---: |
| Near limb ($\mu < 0.5$) | 66 | 4.6° | 90.9% |
| Near disc centre ($\mu \ge 0.85$) | 177 | 40.7° | 24.3% |

Near the limb, 90.9% of spots align within 20° of the local limb tangent (median offset **4.6°**), whereas near disc centre, where projection is negligible and intrinsic shapes dominate, offsets spread out across 0°–90° (median **40.7°**). Deliberately inverting the angle sign ($180^\circ - \mathrm{orientation}$) breaks the near-limb alignment immediately, pushing the median offset from 4.6° to **32.0°** and confirming SSC's angle convention. (For 28 tiny isotropic pores with no defined major axis, orientation is recorded as missing.)

## What we learn

SSC's image-plane shape indices distinguish symmetric from asymmetric McIntosh penumbrae and track Hale magnetic complexity at the population level, while `orientation_deg` reproduces spherical limb foreshortening with the expected sign convention. Because daily NOAA classifications are visual, non-simultaneous, and subject to observer variation, these comparisons serve as population sanity checks rather than an automated McIntosh classifier or flare-forecast test. Note also that pixel discretisation can give tiny pores circularity slightly above 1; see the [data dictionary](../DATA_DICTIONARY.md).

[Download the 53-slot whole-spot table (CSV)](../assets/morphology-spots-stride4.csv) · [Download the 143-region matched NOAA SRS table (CSV)](../assets/morphology-matched-groups.csv) · [Download the full statistical results (JSON)](../assets/morphology-results.json) · [Download the reproducible analysis script (Python)](../assets/morphology-analysis.py)

**References.**
- P. S. McIntosh (1990), [The classification of sunspot groups](https://doi.org/10.1007/BF00158405), *Solar Physics* 125, 251–267.
- P. L. Bornmann & D. Shaw (1994), [Flare rates and the McIntosh active-region classifications](https://doi.org/10.1007/BF00712882), *Solar Physics* 150, 127–146.
- A. E. McCloskey, P. T. Gallagher, & D. S. Bloomfield (2016), [Flaring rates and the evolution of sunspot group McIntosh classifications](https://doi.org/10.1007/s11207-016-0933-y), *Solar Physics* 291, 1711–1738.
- J. Janssens, V. Delouille, F. Clette, & J. Andries (2025), [Solar flare rates and probabilities based on the McIntosh classification: Impacts of GOES/XRS rescaling and revisited sunspot classifications](https://doi.org/10.1051/swsc/2025007), *J. Space Weather Space Clim.* 15, 14.

Observations courtesy of NASA/SDO and the HMI science team; daily active-region classifications courtesy of NOAA/SWPC Solar Region Summaries.

---

[All case studies](index.md) · [← Sunspot shape and viewing geometry](spot-geometry.md) · [Next → Magnetic complexity and polarity inversion lines](magnetic-complexity.md)
