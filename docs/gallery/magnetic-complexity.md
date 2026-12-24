# 8. Magnetic complexity and polarity inversion lines

**May 2010 – December 2025** · 480 matched HARP / NOAA region pairs within 60° of central meridian; 404 with available magnetic diagnostics · `ssc 0.3.2.dev1`

**SSC parameters evaluated:** `magnetic_structure.strong_pil_length_mm`, `near_strong_pil_flux_mx`, `mean_gradient_g_mm`, `active_unsigned_flux_mx`.

A polarity inversion line (PIL) separates positive and negative magnetic fields at the solar surface. Do SSC’s magnetic measurements change systematically across the NOAA/SWPC magnetic complexity classes? We reuse the archive and matching procedure from [Case Study 2](cross-catalog.md), without tuning the measurements to the classifications. Of 480 matched pairs, 76 were withheld by the modelling boundary safeguard.

## Comparing magnetic diagnostics across NOAA Hale classes

![Strong PIL length, nearby flux and mean gradient by NOAA Hale class.](../assets/cross-catalog-hale-pil.svg)

*Figure 1. SSC magnetic diagnostics grouped by NOAA/SWPC classes for 404 matched non-withheld HARPs within 60° of central meridian. Boxes show medians and interquartile ranges. Zeros in logarithmic panels are displayed at the plotting floor.*

Magnetically complex regions are expected to contain stronger or more extended polarity inversion lines (PILs). SSC provides measures related to this behaviour, including an operational analogue of the near-PIL flux discussed by [Schrijver (2007)](https://doi.org/10.1086/511857).

| Median SSC parameter | Alpha (110) | Beta (225) | Beta-gamma (47) | Delta-class (22) |
| --- | ---: | ---: | ---: | ---: |
| Strong PIL length (Mm) | 32.8 | 56.2 | 223.7 | 362.0 |
| Near-strong-PIL flux (10²¹ Mx) | 3.14 | 4.20 | 17.62 | 25.65 |
| Mean gradient (G/Mm) | 39.8 | 43.1 | 48.9 | 49.6 |
| Active unsigned flux (10²¹ Mx) | 3.77 | 5.99 | 18.19 | 31.37 |

The medians increase across the classes, and the ordering persists within 45° of central meridian. Individual distributions overlap substantially, especially for mean gradient, which averages the whole ROI. Complex regions also tend to be larger and carry more flux. This is evidence of a population-level association, not size-independent discrimination, a flare prediction test, or verification of individual PIL lengths.

## What we learn

The class medians suggest that more complex regions tend to have longer strong PILs and more nearby flux. The overlap, the size dependence and the withheld regions limit interpretation. These results do not establish classification accuracy or forecasting skill.

[Download matched 66-group table (CSV)](../assets/cross-catalog-matched-groups.csv) · [Download complete statistics & audit (JSON)](../assets/cross-catalog-results.json) · [Download analysis & figure script (Python)](../assets/cross-catalog-analysis.py) · [Tier-2 U-Net spots (CSV)](../assets/solar-cycles-spots.csv) · [Tier-1 HARP table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- C. J. Schrijver (2007), [A Characteristic Magnetic Field Pattern Associated with All Major Solar Flares and Its Use in Flare Forecasting](https://doi.org/10.1086/511857), *ApJ* 655, L117–L120.
- NOAA Space Weather Prediction Center (SWPC), *Solar Region Summaries (SRS)*, 2010–2025.

Observations courtesy of NASA/SDO and the HMI science team and NOAA/SWPC.

[All case studies](index.md) · [← Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation](morphology.md) · [Next → Magnetic field extrapolation: Critical height and polarity separation](modelling.md)
