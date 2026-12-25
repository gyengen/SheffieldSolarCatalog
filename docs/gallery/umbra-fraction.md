# 11. Umbra-to-whole-spot ratio across Cycles 24 & 25

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 27 full-disc SDO/HMI U-Net continuum snapshots (216-day cadence; 466 whole spots, 419 umbrae; 209 resolved disc-interior spots with $\mu \ge 0.5$) · `ssc 0.3.2.dev1`
>
> **SSC parameters evaluated:** `umbra_fraction`, `has_umbra`, `umbra_count`, `area_msh`, `mu` (plus equivalent area columns).

How much of a sunspot's surface area is occupied by its dark umbra, and does that fraction change with spot size or from one solar cycle to the next? Historical white-light plate catalogues and modern high-resolution continuum observations have reported noticeably different umbra-to-whole-spot ratios, making `umbra_fraction` a direct test of SSC's U-Net whole-spot masks and K-means umbra–penumbra separation.

See [Sunspot segmentation](../MODEL_CARD.md) and [Area, coordinates, and magnetic flux](../science/measurements.md) for how SSC outlines spots and splits umbrae from penumbrae.

## The U-Net sunspot sample

We ran SSC's full continuum U-Net and K-means segmentation on 27 full-disc SDO/HMI snapshots spaced 216 days apart from May 2010 through December 2025 (covering Solar Cycles 24 and 25). This sample contains 466 whole spots, of which 209 lie within viewing cosine $\mu \ge 0.5$ and have a resolved umbra–penumbra split (95 in Cycle 24 and 114 in Cycle 25). Unsplit small pores are kept out of the resolved-umbra comparison.

## Umbra fraction by spot size and solar cycle

![Umbra fraction against spot size and comparison of area-weighted fractions between cycles.](../assets/solar-cycles-umbra.svg)

*Figure 1. Left: Umbra-to-whole-spot area fraction (`umbra_fraction`) versus whole-spot area for 209 resolved disc-interior spots ($\mu \ge 0.5$), with binned medians and interquartile ranges. Right: Area-weighted umbra fractions ($\Sigma U / \Sigma W$) grouped by spot size and solar cycle, compared with historical photographic plate catalogues.*

Larger sunspots devote a smaller share of their total area to the dark umbra (Spearman rank correlation $\rho = -0.716$ across the 209 resolved spots), because mature spots develop extensive filamentary penumbrae around their umbral cores. Among the 55 resolved spots above 20 millionths of a solar hemisphere (MSH), there is no statistically significant centre-to-limb trend with viewing cosine $\mu$ ($p = 0.25$).

For large spots (at least 100 MSH, 22 spots combined), SSC measures area-weighted umbra fractions of **0.211 in Cycle 24** and **0.222 in Cycle 25** (**0.217** combined). That sits squarely within the range reported by high-resolution continuum studies (Brandt et al. 1990; Martínez Pillet et al. 1993) and above the 0.14–0.17 range typical of historical photographic plate catalogues such as RGO and Kodaikanal ([Hathaway 2013](https://doi.org/10.1007/s11207-013-0291-y); [Carrasco et al. 2018](https://doi.org/10.1007/s11207-018-1328-z); [Jha et al. 2019](https://doi.org/10.1007/s11207-019-1462-2)). [Case Study 2](cross-catalog.md) examines how differences in the outer penumbral boundary explain much of that offset between catalogues.

## What we learn

Across Solar Cycles 24 and 25, SSC's U-Net and K-means pipeline reproduces the expected drop in umbral area fraction with increasing spot size, shows no obvious foreshortening bias above 20 MSH, and yields large-spot umbral fractions consistent with modern continuum studies. Because the sample contains only 22 large spots across 27 snapshots, the similar Cycle 24 and Cycle 25 values provide a population sanity check rather than a precision measurement of long-term cycle stability.

[Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv)

**References.**
- P. N. Brandt, W. Schmidt, & M. Steinegger (1990), On the umbra-penumbra area ratio of sunspots, *Solar Physics* 129, 191–194.
- V. Martínez Pillet, F. Moreno-Insertis, & M. Vázquez (1993), The distribution of sunspot decay rates, *A&A* 274, 521–532.
- D. H. Hathaway (2013), [A Curious History of Sunspot Penumbrae](https://doi.org/10.1007/s11207-013-0291-y), *Solar Physics* 286, 347–356.
- V. M. S. Carrasco, J. M. Vaquero, R. M. Trigo, & M. C. Gallego (2018), [A Curious History of Sunspot Penumbrae: An Update](https://doi.org/10.1007/s11207-018-1328-z), *Solar Physics* 293, 104.
- B. K. Jha, S. Mandal, & D. Banerjee (2019), [Study of Sunspot Penumbra to Umbra Area Ratio Using Kodaikanal White-Light Digitised Data](https://doi.org/10.1007/s11207-019-1462-2), *Solar Physics* 294, 72.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Magnetic flux, polarity separation, and critical height](flux-scaling.md) · [Next → Tracking the solar cycle against WDC-SILSO](silso-cycle.md)
