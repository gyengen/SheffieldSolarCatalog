# 7. Cross-catalogue comparison: Debrecen, NOAA/SWPC, and WDC-SILSO

**May 2010 – December 2025 (Solar Cycles 24 & 25)** · 27 full-SSC U-Net snapshots (`66` NOAA active-region groups across `466` whole spots) + 208 valid Tier-1 HARP snapshots (`1,046` region rows) compared with Debrecen HMIDD (`N = 17` co-temporal HMI pairs), Debrecen DPD (`N = 26` white-light / `N = 408` HARP pairs), NOAA/SWPC SRS (`N = 61` white-light / `N = 404` non-withheld Hale-classified `magnetic_structure` pairs), and WDC-SILSO V2.0 (`N = 193` non-withheld daily slots; `15` all-withheld slots audited separately) · `ssc 0.3.2.dev1`

Different solar catalogues see the same Sun through different instruments, segmentation methods and group definitions. How similar are their measurements? We compare SSC with Debrecen HMIDD (hourly HMI images), Debrecen DPD (daily ground-based white-light observations), NOAA/SWPC Solar Region Summaries (daily operational reports), and WDC-SILSO daily Sunspot Number V2.0.

**No catalogue is treated as ground truth for segmentation accuracy.** The aim is to understand where measurements agree, where they differ, and how scientific relationships survive these differences. HMIDD and SSC share HMI observations but process them differently.

## Matching and aggregation rules

We reuse the archive from [Case Study 5](solar-cycles.md), matching by UTC date and NOAA region number. HMIDD uses the nearest exposure within two hours (median difference 0.01 minutes); DPD has a median time difference of 2.7 hours. NOAA reports are matched to the preceding observation day. For group coordinates we use area-weighted means (circular means for Carrington longitude).

Whole-spot area includes all detected spots. Umbral and penumbral areas are summed only over spots with a resolved internal split. Unsplit spots are not silently assigned zero umbral area or labelled as penumbra; the results JSON includes sensitivity to treating them as entirely umbral. The [analysis script](../assets/cross-catalog-analysis.py) records the aggregation and matching rules in full.

## Heliographic and disc-position agreement across catalogues

![Coordinates of matched active-region groups in SSC and other catalogues.](../assets/cross-catalog-coordinates.svg)

*Figure 1. Group centroids: Carrington longitude, heliographic latitude and fractional disc radius. The diagonal is equality, not a fitted calibration.*

Typical coordinate offsets are small, particularly for nearly simultaneous HMIDD observations. But the full spread matters more than a correlation close to one.

| Catalogue | Matched groups | Median longitude offset | Longitude RMS difference | Median latitude offset |
| --- | ---: | ---: | ---: | ---: |
| HMIDD | 17 | +0.17° | 1.62° | −0.11° |
| DPD | 26 | +0.29° | 1.28° | −0.01° |
| NOAA/SWPC | 61 | −0.28° | 2.72° | +0.03° |

Three HMIDD longitude differences reach 3–4°. They involve small or dispersed groups and near-limb observations; group membership and timing may contribute. The fractional disc radius $r_{\mathrm{arcsec}}/(r_{\mathrm{arcsec}}+d_{\mathrm{limb}})$ has median offset −0.0013 and RMS difference 0.023 solar radii against HMIDD. This supports consistency of the normalised coordinate; it does not independently establish absolute accuracy of both contributing distances.

## Whole-spot versus umbral areas: why the two behave so differently

![Whole-spot and umbral group areas and area ratios by group size.](../assets/cross-catalog-areas.svg)

*Figure 2. Left: Whole-spot area comparisons (the stack at 10 MSH reflects NOAA reporting). Centre: Resolved umbral area. Right: Median area ratios with interquartile ranges for small, medium and large groups. The guides show equality and a descriptive ratio of 0.65; neither is a calibration.*

The whole-spot measurements correlate strongly, yet individual differences can be large. The median ratios describe the sample, not the agreement of every group.

| Whole-spot area comparison | Groups | Pearson $r$ | Median SSC / catalogue | Median absolute relative difference |
| --- | ---: | ---: | ---: | ---: |
| NOAA/SWPC | 61 | 0.934 | 0.951 | 46.4% |
| Debrecen HMIDD | 17 | 0.980 | 0.654 | 34.6% |
| Debrecen DPD | 26 | 0.983 | 0.617 | 38.3% |

The absolute relative differences use each comparison catalogue as the denominator, solely to describe the scale of differences, not to designate it as truth. The underlying group table provides the individual ratios.

The interesting feature is how the pattern changes when we look inside the spot. The median whole-spot ratios for groups below 50 MSH are only about 0.36–0.40, compared with about 0.74–0.75 against Debrecen for groups above 150 MSH.

- **Umbral areas:** Median SSC/DPD is 1.069 (24 groups) and SSC/HMIDD is 0.831 (17). For large groups (at least 150 MSH), the median ratios are close to 1.01 in both comparisons (11 and 7 groups respectively); individual differences remain appreciable. DPD/HMIDD itself has a median umbral ratio of 0.743 on their 17 common groups.
- **Penumbra-only areas:** Comparing split spots gives median SSC/HMIDD and SSC/DPD ratios of 0.563 and 0.471. The area discrepancy is concentrated in the non-umbral component. The gradual penumbral boundary and differences in small-pore inclusion are plausible contributors, along with group membership and observation timing. The aggregate comparison cannot isolate these effects.
- **Umbra fraction:** On the same 17 common regions, the median group fraction is 0.142 (DPD), 0.206 (HMIDD) and 0.277 (SSC). The treatment of unsplit pores changes SSC's fraction further, particularly in small groups.

DPD/NOAA whole-spot area has a median ratio of 1.477 in the matched sample, similar to the historical difference discussed by [Balmaceda et al. (2009)](https://doi.org/10.1029/2009JA014299). But these results do not establish a universal conversion factor. Absolute areas and area fractions from different catalogues should not be assumed interchangeable.

## Consistency between SSC PIL diagnostics and NOAA Hale magnetic classes

![Strong PIL length, nearby flux and mean gradient by NOAA Hale class.](../assets/cross-catalog-hale-pil.svg)

*Figure 3. SSC magnetic diagnostics grouped by NOAA/SWPC classes for 404 matched non-withheld HARPs within 60° of central meridian. Boxes show medians and interquartile ranges. Zeros in logarithmic panels are displayed at the plotting floor.*

Magnetically complex regions are expected to contain stronger or more extended polarity inversion lines (PILs). SSC provides measures related to this behaviour, including an operational analogue of the near-PIL flux discussed by [Schrijver (2007)](https://doi.org/10.1086/511857).

| Median SSC parameter | Alpha (110) | Beta (225) | Beta-gamma (47) | Delta-class (22) |
| --- | ---: | ---: | ---: | ---: |
| Strong PIL length (Mm) | 32.8 | 56.2 | 223.7 | 362.0 |
| Near-strong-PIL flux (10²¹ Mx) | 3.14 | 4.20 | 17.62 | 25.65 |
| Mean gradient (G/Mm) | 39.8 | 43.1 | 48.9 | 49.6 |
| Active unsigned flux (10²¹ Mx) | 3.77 | 5.99 | 18.19 | 31.37 |

The medians increase across the classes, and the ordering persists within 45° of central meridian. Individual distributions overlap substantially, especially for mean gradient, which averages the whole ROI. Complex regions also tend to be larger and carry more flux. This is evidence of a population-level association, not size-independent discrimination, a flare prediction test, or verification of individual PIL lengths.

## Solar-cycle consistency with WDC-SILSO V2.0 and missing-magnetic-data audit

![SSC magnetic activity and sunspot area compared with the SILSO daily sunspot number.](../assets/cross-catalog-silso.svg)

*Figure 4. Left: 13-rotation rolling means of SSC's available active flux and SILSO sunspot number. Right: Unsmoothed matched dates; red crosses mark 15 all-withheld dates at the plotting baseline, not measured zero flux.*

SSC's full-disc spot area and available-region magnetic flux follow the broad solar cycle seen in SILSO. Across 26 U-Net dates, area and sunspot number correlate at $r = 0.898$; for 193 valid magnetic slots (including genuine zeros), $r = 0.838$. Area, flux and sunspot number are different measures of activity, not interchangeable quantities.

As a further comparison, SSC active unsigned flux and DPD area correlate at log–log $r = 0.810$ (275 disc-interior HARPs). The archive also illustrates an important limitation. Of 1,046 numbered HARPs, 380 had magnetic models withheld. In 141 active slots some regions were omitted; in 15 all were omitted. Those 15 should be treated as missing, rather than zero flux. The 20 confirmed spotless discs and six valid weak-field slots with genuine zero above-threshold flux are retained. The [full audit](../assets/cross-catalog-results.json) includes the data-gap accounting and the effect of tightening the longitude cut.

## What we learn

The catalogues locate active regions similarly on average and show related activity patterns. Their absolute areas can differ substantially, especially for small groups and the non-umbral component. That makes this comparison useful in its own right: a researcher combining catalogues can see where methodological differences may matter and investigate them without assuming one catalogue is the reference standard.

[Download matched 66-group table (CSV)](../assets/cross-catalog-matched-groups.csv) · [Download complete statistics & audit (JSON)](../assets/cross-catalog-results.json) · [Download analysis & figure script (Python)](../assets/cross-catalog-analysis.py) · [Tier-2 U-Net spots (CSV)](../assets/solar-cycles-spots.csv) · [Tier-1 HARP table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- C. J. Schrijver (2007), [A Characteristic Magnetic Field Pattern Associated with All Major Solar Flares and Its Use in Flare Forecasting](https://doi.org/10.1086/511857), *ApJ* 655, L117–L120.
- L. A. Balmaceda, S. K. Solanki, N. A. Krivova, & S. Foster (2009), [A homogeneous database of sunspot areas covering more than 130 years](https://doi.org/10.1029/2009JA014299), *J. Geophys. Res.* 114, A07104.
- F. Clette & L. Lefèvre (2015), SILSO World Data Center (2010–2025), [Sunspot Number Version 2.0](https://doi.org/10.24414/qnza-ac80), Royal Observatory of Belgium.
- D. H. Hathaway (2015), [The Solar Cycle](https://doi.org/10.1007/lrsp-2015-4), *Living Reviews in Solar Physics* 12, 4.
- T. Baranyi, L. Győri, & A. Ludmány (2016), [On-line Tools for Solar Data Compiled at the Debrecen Observatory and Their Extensions with the Greenwich Sunspot Data](https://arxiv.org/abs/1606.00669), *Solar Physics* 291, 3081–3102.
- L. Győri, A. Ludmány, & T. Baranyi (2017), [Comparative analysis of Debrecen sunspot catalogues](https://doi.org/10.1093/mnras/stw2667), *MNRAS* 465, 1259–1273.
- NOAA Space Weather Prediction Center (SWPC), *Solar Region Summaries (SRS)*, 2010–2025.

Observations courtesy of NASA/SDO and the HMI science team, Debrecen Heliophysical Observatory, NOAA/SWPC, and WDC-SILSO (Royal Observatory of Belgium).

[All case studies](index.md) · [← Sunspot scaling: Magnetic flux, darkness, morphology, and foreshortening](spot-scaling.md) · [Next → Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation](morphology.md)
