# 3. Umbral size and brightness

**23 June – 6 July 2023** · 23 NOAA groups · 77 sunspots · 118 umbrae · SDO/HMI continuum

## Are larger umbrae darker across different sunspot groups?

[Mathew et al. (2007, Figure 12b and Table 2)](https://doi.org/10.1051/0004-6361:20066356) found that mean umbral brightness decreases as umbral radius increases. They described this relationship with a power law. We tested whether SSC recovers the same trend across both solar hemispheres.

**Larger umbrae were generally darker.** In the SSC fit, doubling the radius corresponds to a decrease in mean brightness of **9.9%**, compared with **19.1%** in the published fit.

![Mean brightness versus equivalent umbral radius for 118 umbrae in 23 groups. The orange SSC curve falls more gradually than the green published curve.](../assets/noaa-13354-brightness.svg)

*Figure 1. Each blue point is one umbra. The orange curve gives each NOAA group equal weight. The dashed green curve uses the published coefficients. The dotted extension falls below the smallest binned radius in the paper’s Figure 12b, approximately 2.3 arcseconds.*

## Does one group drive the result?

We selected one observation for each of the 23 qualifying groups, 12 in the northern hemisphere and 11 in the southern hemisphere. NOAA 13354 contributed 21 of the 118 umbrae, but only one group’s share of the fit. **Removing NOAA 13354 changed the exponent from −0.150 to −0.148.** Removing each group in turn gave exponents from −0.165 to −0.137.

## How closely do the measurements follow the published curve?

For equivalent radius $r$ in arcseconds, the equations give mean umbral intensity $I$ as a fraction of the local quiet-Sun intensity $I_{QS}$.

| Data | Fitted power law |
|---|---|
| Mathew et al., SOHO/MDI | $I/I_{QS}=0.8297\,r^{-0.3052}$ |
| SSC, SDO/HMI | $I/I_{QS}=0.6146\,r^{-0.150}$ |

74 of the 118 umbrae were smaller than 2.3 arcseconds. Restricting the fit to the 44 larger umbrae gave an exponent of **−0.427**. The fitted slope depends on which sizes we include.

Mathew et al. grouped mostly regular sunspots near disc centre into bins of ten and corrected the MDI data for stray light and spectral line effects. We fitted individual HMI umbrae over a wider range of viewing angles, including multiple cores in complex spots. The SSC measurements reproduce the direction of the published trend. The exact exponent is sensitive to sample selection.

??? info "Group selection and measurements"

    We screened all 29 numbered groups in the NOAA Solar Region Summaries covering the observations. We used one full-disc HMI continuum image per day at 00:00 TAI and the 12:00 TAI image on 6 July. We checked the final 18:00 TAI frame separately because its HMI quality flag was nonzero. For the two later frames, we shifted the 7 July NOAA positions east by 6.6° and 3.3°, respectively, to account for solar rotation.

    We processed image tiles around reported positions within 75° of the central meridian with SSC 0.2.0.dev28, using U-Net for whole spots and the default 15% relative K-means contrast threshold for umbrae. We matched whole-spot centres to NOAA positions within 4° in latitude and half the reported longitudinal extent plus 3° in longitude. We excluded ambiguous matches, allowing an extra degree of latitude when checking for a second candidate.

    We required at least 10 pixels per umbra and $\mu\geq0.5$, where $\mu$ is the cosine of the viewing angle from the surface normal. For each group we chose the qualifying image closest to the central meridian by reported longitude, taking the earlier image for ties. Three groups had qualifying sizes only near the limb. Three others had no umbra that matched our position and detection criteria in clean images. A failed match does not establish that the group lacked an umbra.

    The equivalent radius is the radius of a circle with the same projection-corrected area. We converted it to arcseconds using the recorded Sun–spacecraft distance. We divided each umbra’s mean limb-darkening-corrected continuum intensity by the median positive, finite intensity outside detected spots in the processed part of a 241 × 241 pixel window centred on its parent spot.

??? info "Fit and sensitivity checks"

    We fitted $I/I_{QS}=C r^b$ by nonlinear least squares in relative intensity. In the main fit each squared residual has weight $1/n_g$, where $n_g$ is the number of retained umbrae in that group. A negative exponent means that brightness decreases as radius increases.

    | Selection | Groups | Umbrae | Exponent |
    |---|---:|---:|---:|
    | Main fit | 23 | 118 | −0.150 |
    | Exclude NOAA 13354 | 22 | 97 | −0.148 |
    | Equal weight per umbra | 23 | 118 | −0.174 |
    | All qualifying times, including repeats | 23 | 436 | −0.163 |
    | Largest umbra per spot | 23 | 77 | −0.161 |
    | Near disc centre ($\mu>0.94$) | 9 | 47 | −0.123 |
    | At least 20 pixels | 20 | 90 | −0.243 |
    | At least 50 pixels | 16 | 49 | −0.390 |
    | Radius ≥ 2.3 arcsec | 16 | 44 | −0.427 |
    | Allow nearest match in overlap | 23 | 117 | −0.151 |
    | Allow flagged 6 July frame | 23 | 117 | −0.145 |

    The repeated-time check includes multiple observations of the same umbrae, with equal total weight per group. On the main sample the group-weighted root-mean-square difference was 5.9 percentage points of quiet-Sun brightness for the SSC fit and 15.2 for the published formula, including its extrapolation. We fitted the SSC curve to these same data. Intensity also helps define the umbral boundaries, so this comparison cannot independently verify segmentation accuracy.

[Measurements and fitted values (CSV)](../assets/noaa-13354-brightness.csv) · [Selection for all 29 groups (CSV)](../assets/umbral-brightness-groups.csv)

Filter `in_figure` to `True` for the plotted umbrae. The measurements file includes candidate detections from other frames and those excluded by the selection criteria. The two model columns evaluate the curves in Figure 1 at each radius. Brightness is expressed as a percentage of the local quiet Sun. Times use International Atomic Time (TAI).

**Reference.** S. K. Mathew, V. Martínez Pillet, S. K. Solanki & N. A. Krivova (2007), [Properties of sunspots in cycle 23. I. Dependence of brightness on sunspot size and cycle phase](https://doi.org/10.1051/0004-6361:20066356), *Astronomy & Astrophysics* 465, 291–304.

Observations courtesy of NASA/SDO and the HMI science team.

[← Sunspot group growth](noaa-13354-growth.md) · [Next → Scientific methods](../science/index.md)
