# 3. Umbral size and brightness

**NOAA 13354 · 29 June 2023, 00:00 TAI** · SDO/HMI continuum image · 26 umbrae in 14 sunspots

## How does brightness change with umbral size?

[Mathew et al. (2007, Figure 12b and Table 2)](https://doi.org/10.1051/0004-6361:20066356) found that larger umbrae were darker. They described the mean continuum intensity of an umbra relative to the quiet Sun, $I/I_{QS}$, with a power law. For equivalent umbral radius $r$ in arcseconds, their SOHO/MDI fit was

$$
I/I_{QS} = 0.8297\,r^{-0.3052}.
$$

## What SSC measured

We fitted the same power law to 26 umbrae in NOAA 13354 near the central meridian. The SSC measurements gave

$$
I/I_{QS} = 0.6462\,r^{-0.210}.
$$

![Mean umbral brightness versus equivalent radius. The orange SSC fit declines more gradually than the published green curve. The curves are closest at large radii.](../assets/noaa-13354-brightness.svg)

*Figure 1. Each blue point is one SSC measurement. The orange line is our fit. The dashed green line uses the published coefficients. The dotted portion extends that formula below the smallest binned radius shown in the paper’s Figure 12b (about 2.3 arcseconds).*

**SSC recovered the decrease in brightness with increasing radius, with a shallower slope than the published fit.** Doubling the radius corresponds to a 13.5% decrease in mean brightness in the SSC fit and a 19.1% decrease in the published fit.

The root-mean-square difference between the measurements and the SSC fit was **4.8 percentage points** of quiet-Sun brightness. For the published curve it was **13.0 percentage points** across all 26 umbrae and **8.4 percentage points** for the 11 at or above 2.3 arcseconds.

## What this verifies

The expected trend is present in this active region. The fitted exponent differs from the published value. The authors grouped mostly regular sunspots into bins of ten and corrected MDI observations for stray light and spectral line effects. We fitted individual HMI umbrae in one complex group. These differences limit how closely we can compare the coefficients.

??? info "Measurement method and sensitivity checks"

    We selected umbrae south of 20° N in HARP 9729 to separate NOAA 13354 from NOAA 13351. We retained umbrae covering at least 10 pixels. The equivalent radius is the radius of a circle with the same projection-corrected area. We converted it to arcseconds using the Sun–spacecraft distance recorded for each observation.

    SSC estimates quiet-Sun brightness from the median positive, finite, limb-darkening-corrected continuum intensity outside detected spots in the cutout. We fitted $I/I_{QS}=C r^b$ by unweighted nonlinear least squares in relative intensity. Both $C$ and $b$ were free. The SSC curve was fitted to these same points, so its smaller residuals measure agreement within this sample.

    We repeated the fit for the image in Figure 1, changing one selection criterion at a time. The contrast threshold is the minimum difference between the two K-means cluster means inside a spot, expressed as a percentage of the brighter mean.

    | Selection | Umbrae | Exponent $b$ |
    |---|---:|---:|
    | 10 pixels or more, 15% contrast (Figure 1) | 26 | −0.210 |
    | 20 pixels or more | 20 | −0.211 |
    | 50 pixels or more | 13 | −0.209 |
    | 20% minimum contrast | 19 | −0.170 |
    | 25% minimum contrast | 13 | −0.128 |
    | Largest retained umbra per spot | 14 | −0.215 |

    Increasing the minimum size had little effect on the exponent. Tightening the contrast threshold made the fitted slope shallower. Intensity helps define the umbral boundaries, so this check cannot establish their accuracy independently.

    We also fitted each of 16 images taken six hours apart from 27 to 30 June separately. All 16 exponents were negative, with a median of −0.159. Some umbrae recur across images.

[Download SSC measurements and model values (CSV)](../assets/noaa-13354-brightness.csv) · [Watch the image sequence](images.md#visualising-active-region-evolution)

Filter `in_figure` to `True` for the plotted points. The CSV gives brightness as a percentage of quiet Sun. `mathew_pct` uses the published formula, and `ssc_fit_pct` gives the fit for each image for umbrae of at least 10 pixels. Observation slots use International Atomic Time (TAI).

**Reference.** S. K. Mathew, V. Martínez Pillet, S. K. Solanki & N. A. Krivova (2007), [Properties of sunspots in cycle 23. I. Dependence of brightness on sunspot size and cycle phase](https://doi.org/10.1051/0004-6361:20066356), *Astronomy & Astrophysics* 465, 291–304.

Observations courtesy of NASA/SDO and the HMI science team.

[← Sunspot group growth](noaa-13354-growth.md) · [Next → Scientific methods](../science/index.md)
