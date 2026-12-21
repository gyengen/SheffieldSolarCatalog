# 3. Umbral size and brightness

**NOAA 13354 · 29 June 2023, 00:00 TAI** · SDO/HMI continuum image · 26 umbrae in 14 sunspots

## Are larger umbrae darker?

[Mathew et al. (2007, Figure 11)](https://doi.org/10.1051/0004-6361:20066356) found that the mean continuum intensity of a sunspot’s dark core, the umbra, decreases as its radius increases. We checked whether SSC recovers this relationship within one active region near the central meridian.

## What SSC measured

![Scatter plot of 26 umbrae in NOAA 13354. Mean brightness generally decreases as equivalent umbral radius increases. The largest umbra has a radius of 9.8 Mm and a mean brightness of 38% of the quiet Sun.](../assets/noaa-13354-brightness.svg)

*Figure 1. Each point represents one umbra in the same image. The horizontal axis gives the radius of a circle with the same projection-corrected area as the umbra. One megametre (Mm) equals 1,000 km. The vertical axis gives mean continuum intensity as a percentage of the local quiet-Sun estimate.*

**Larger umbrae were generally darker.** The 17 umbrae with radii below 2 Mm had a median brightness of **61.4%** of the quiet Sun. For the nine with radii of 2 Mm or more, the median was **45.4%**.

Across all 26 points, the Spearman rank correlation between radius and brightness was **−0.845**. This measures how consistently larger radii correspond to lower brightness. A value of −1 would mean that every increase in radius corresponds to a decrease in brightness.

## How consistent was the result?

We repeated the comparison separately in 16 images taken six hours apart from 27 to 30 June. The correlation was negative in every image, ranging from −0.86 to −0.42. Some umbrae appear in successive images, so these are repeated checks on one region.

The SSC measurements reproduce the direction of the published relationship. This gives a sanity check on umbral area and brightness measurements. The original study used SOHO/MDI with different intensity corrections, so our comparison concerns the trend alone.

??? info "Measurement method and sensitivity checks"

    We selected umbrae south of 20° N in HARP 9729 to separate NOAA 13354 from NOAA 13351. We retained umbrae covering at least 10 pixels. For each umbra, we calculated the equivalent radius from its area as $r=\sqrt{A/\pi}$. SSC estimates the local quiet-Sun intensity from the median positive, finite, limb-darkening-corrected continuum intensity outside detected spots in the cutout.

    We repeated the calculation for the image in Figure 1, changing one selection criterion at a time. The contrast threshold is the minimum difference between the two K-means cluster means inside a spot, expressed as a percentage of the brighter mean. It is separate from the quiet-Sun reference on the vertical axis.

    | Selection | Umbrae | Spearman coefficient |
    |---|---:|---:|
    | 10 pixels or more, 15% contrast (Figure 1) | 26 | −0.845 |
    | 20 pixels or more | 20 | −0.798 |
    | 50 pixels or more | 13 | −0.769 |
    | 20% minimum contrast | 19 | −0.807 |
    | 25% minimum contrast | 13 | −0.742 |
    | Largest retained umbra per spot | 14 | −0.859 |

    Intensity also determines the umbral boundaries, so this check cannot independently establish their accuracy.

[Download SSC measurements for all 16 images (CSV)](../assets/noaa-13354-brightness.csv) · [Watch the image sequence](images.md#visualising-active-region-evolution)

The CSV includes smaller umbrae for comparison. Filter `in_figure` to `True` for the 26 plotted points. Observation slots use International Atomic Time (TAI).

**Reference.** S. K. Mathew, V. Martínez Pillet, S. K. Solanki & N. A. Krivova (2007), [Properties of sunspots in cycle 23. I. Dependence of brightness on sunspot size and cycle phase](https://doi.org/10.1051/0004-6361:20066356), *Astronomy & Astrophysics* 465, 291–304.

Observations courtesy of NASA/SDO and the HMI science team.

[← Sunspot group growth](noaa-13354-growth.md) · [Next → Scientific methods](../science/index.md)
