# 3. Sunspot group growth

> **Dataset:** NOAA 13354 · 26–30 June 2023 · 19 SDO/HMI continuum images · Six-hour sampling · `ssc 0.2.0.dev26`
>
> **SSC parameters evaluated:** `area_msh` (group sum), `lat_deg`, observation times and NOAA region identifiers.

## How do sunspot groups grow?

[Muraközy, Baranyi & Ludmány (2014)](https://doi.org/10.1007/s11207-013-0416-3) studied 223 sunspot groups. They fitted an asymmetric Gaussian to the combined umbral and penumbral area of the leading and following parts of each group separately. This empirical formula allows the area to grow and decay at different rates.

$$
A(t)=H\exp\left[-\frac{(t-t_M)^2}{D[1+a(t-t_M)]}\right]
$$

In [Equation 3 of the paper](https://arxiv.org/pdf/1309.1604#page=8), $H$ is the peak area, $t_M$ is the time of the peak, and $D$ and $a$ control the width and asymmetry of the curve.

## Does NOAA 13354 follow this profile?

We fitted the same formula to the **total area of the whole group**. At each observation we summed the projection-corrected areas of the spots SSC detected south of 20° N in HARP 9729. This latitude cut separates NOAA 13354 from neighbouring NOAA 13351 in the same HMI images.

![SSC area measurements rise from 9 to 1,119 MSH and level off near 1,100 MSH. The fitted asymmetric Gaussian closely follows the rise and plateau.](../assets/noaa-13354-growth.svg)

*Figure 1. Blue points show SSC measurements. The orange curve is the least-squares fit to those 19 points. MSH denotes millionths of a solar hemisphere. The date ticks mark noon in International Atomic Time (TAI).*

The measured area grew from **9 MSH on 26 June to 1,119 MSH on 29 June**, then remained near 1,100 MSH through 30 June. The root-mean-square difference between the fitted curve and the measurements was **21.4 MSH**, or **1.9% of the largest measured area**.

## What we learn

SSC captures the rapid growth and levelling off of this group, and the published functional form describes the 19 measurements well. The 1.9% residual measures goodness of fit to these same data, not the accuracy of the measured areas. This is an example of how SSC can support growth studies, not a validation of the full growth-and-decay law: our observations end before the full decay phase.

[Download the measurements and fitted areas (CSV)](../assets/noaa-13354-growth.csv) · [Watch the image sequence](../guide/segmentation.md#visualising-active-region-evolution)

**Reference.** J. Muraközy, T. Baranyi & A. Ludmány (2014), [Sunspot Group Development in High Temporal Resolution](https://doi.org/10.1007/s11207-013-0416-3), *Solar Physics* 289, 563–577.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Cross-catalogue comparison: Debrecen, NOAA/SWPC, and WDC-SILSO](cross-catalog.md) · [Next → Magnetic evolution of NOAA 13354](noaa-13354.md)
