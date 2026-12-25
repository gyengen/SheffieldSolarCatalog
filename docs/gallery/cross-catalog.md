# 2. Cross-catalogue comparison: Debrecen, NOAA/SWPC, and WDC-SILSO

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 27 U-Net sunspot snapshots (66 NOAA active-region groups, 466 whole spots) + 208 active-region magnetogram snapshots (1,046 HARPs), compared with Debrecen HMIDD (17 matched groups), Debrecen DPD (26 white-light / 408 HARP pairs), NOAA/SWPC SRS (61 groups), and WDC-SILSO V2.0 (193 daily slots) · `ssc 0.3.2.dev1`
>
> **SSC parameters evaluated:** `lat_deg`, `lon_deg`, `lcm_deg`, `r_arcsec`, `limb_distance_arcsec`, `area_msh`, `umbra_fraction`, `magnetic_structure.latitude_deg`, `active_unsigned_flux_mx`, and observation/region identifiers.

Different solar catalogues observe the same Sun through different instruments, segmentation methods, and group definitions. Here we compare SSC with four widely used external records: **Debrecen HMIDD** (hourly HMI images, 2010–2014), **Debrecen DPD** (daily ground-based white-light observations, 2010–2018), **NOAA/SWPC Solar Region Summaries** (daily operational reports, 2010–2025), and the **WDC-SILSO daily Sunspot Number V2.0** (2010–2025).

**No catalogue is treated as ground truth.** The goal is to see where measurements agree, where they diverge, and why.

## How the catalogues were matched

We reuse the 27-day magnetic active-region series from [Case Study 1](solar-cycles.md) and the 216-day U-Net sunspot series from [Case Study 11](umbra-fraction.md), matching active-region groups by UTC date and NOAA number. Because HMIDD ends in 2014 and DPD ends in 2018, fewer U-Net dates overlap those catalogues (17 and 26 groups) than NOAA/SWPC (61 groups). HMIDD exposures are nearly simultaneous with SSC (median difference 0.0 minutes), DPD differs by a median of 2.7 hours, and NOAA daily reports correspond to the preceding observation day.

Group positions are area-weighted averages across all spots in each group. Whole-spot areas sum every detected spot, while umbral and penumbral areas sum only spots with a resolved umbra–penumbra split (unsplit pores are kept out of the umbral/penumbral totals rather than silently counted as zero umbra). Full matching and aggregation rules are recorded in the [analysis script](../assets/cross-catalog-analysis.py).

## Active-region positions across catalogues

![Coordinates of matched active-region groups in SSC and other catalogues.](../assets/cross-catalog-coordinates.svg)

*Figure 1. Matched active-region group centroids in Carrington longitude, heliographic latitude, and fractional disc radius ($r / R_\odot$). Dashed diagonals show one-to-one equality.*

Typical coordinate offsets between SSC and the external catalogues are small, especially against nearly simultaneous HMIDD observations:

| Catalogue | Matched groups | Median longitude offset | Longitude RMS difference | Median latitude offset |
| --- | ---: | ---: | ---: | ---: |
| HMIDD | 17 | +0.17° | 1.62° | −0.11° |
| DPD | 26 | +0.29° | 1.28° | −0.01° |
| NOAA/SWPC | 61 | −0.28° | 2.72° | +0.03° |

Three HMIDD longitude differences reach 3–4°; all involve small or dispersed groups near the limb, where group-boundary choices and small timing offsets shift the centroid. Across the larger 27-day active-region series (408 matched HARP/DPD pairs in 2010–2018), SSC's `magnetic_structure.latitude_deg` agrees with DPD latitude to a median offset of +0.01° (MAD 0.94°, RMS difference 2.14°, Pearson correlation $r = 0.990$). Against HMIDD, SSC's normalised radial disc position $r_{\mathrm{arcsec}}/(r_{\mathrm{arcsec}}+d_{\mathrm{limb}})$ has a median offset of −0.0013 and an RMS difference of 0.023 solar radii.

## Whole-spot versus umbral areas: why the two behave so differently

![Whole-spot and umbral group areas and area ratios by group size.](../assets/cross-catalog-areas.svg)

*Figure 2. Left: Whole-spot group areas (the horizontal stack at 10 MSH reflects NOAA's rounding floor). Centre: Resolved umbral group areas. Right: Median SSC-to-catalogue area ratios with interquartile ranges for small, medium, and large groups. Dashed lines mark 1:1 equality and a 0.65 visual guide.*

Whole-spot areas correlate tightly across catalogues, yet their absolute scales differ noticeably — and individual groups show substantial scatter:

| Whole-spot area comparison | Groups | Pearson $r$ | Median SSC / catalogue | Median absolute relative difference |
| --- | ---: | ---: | ---: | ---: |
| NOAA/SWPC | 61 | 0.934 | 0.951 | 46.4% |
| Debrecen HMIDD | 17 | 0.980 | 0.654 | 34.6% |
| Debrecen DPD | 26 | 0.983 | 0.617 | 38.3% |

The difference depends strongly on group size: for small groups below 50 MSH, SSC's median whole-spot area is only 0.36–0.40 times Debrecen's, rising to 0.73–0.74 times Debrecen (`0.732` DPD, `0.744` HMIDD) for large groups above 150 MSH. Splitting each group into umbra and penumbra reveals where that offset comes from:

- **Umbral areas agree much more closely:** Median ratios are 1.069 against DPD (24 groups) and 0.831 against HMIDD (17 groups), converging near **1.01** against both Debrecen catalogues for large groups above 150 MSH (11 and 7 groups). Even between the two Debrecen catalogues themselves, DPD/HMIDD has a median umbral ratio of 0.743 across their 17 shared groups.
- **Penumbra-only areas carry most of the difference:** Across split spots, SSC's penumbral area is a median **0.563× HMIDD** and **0.471× DPD**. The gradual outer edge of the penumbra and how small pores are included are the natural places where different segmentation methods diverge.
- **Umbra-to-whole-spot fraction shifts accordingly:** Across the exact same 17 matched groups, the median umbral area fraction steps up from **0.142 (DPD)** to **0.206 (HMIDD)** to **0.277 (SSC)** — explaining why SSC's umbral fraction sits above historical plate catalogues in [Case Study 11](umbra-fraction.md).

Even the external catalogues differ substantially from one another: DPD's whole-spot area is a median 1.477 times NOAA/SWPC's in this sample, consistent with the historical offset reported by [Balmaceda et al. (2009)](https://doi.org/10.1029/2009JA014299). Absolute sunspot areas and umbral fractions are therefore catalogue-dependent and should not be mixed across catalogues without accounting for scale differences.

<span id="consistency-between-ssc-pil-diagnostics-and-noaa-hale-magnetic-classes"></span>

The companion comparison of SSC's magnetic polarity-inversion-line diagnostics with NOAA Hale classes is covered in [Case Study 8](magnetic-complexity.md).

## Tracking the solar cycle against WDC-SILSO

![SSC magnetic activity and sunspot area compared with the SILSO daily sunspot number.](../assets/cross-catalog-silso.svg)

*Figure 3. Left: 13-rotation running means of SSC active unsigned magnetic flux and the WDC-SILSO daily sunspot number. Right: Individual matched dates; red crosses mark 15 active dates where all magnetic regions were withheld near the limb (plotted on the baseline to distinguish them from genuine zeros).*

Both SSC's full-disc sunspot area and its active-region magnetic flux track the WDC-SILSO daily sunspot number across Cycles 24 and 25. Across the 26 U-Net dates, SSC spot area and SILSO sunspot number have a Pearson correlation $r = 0.898$; across 193 valid magnetic dates, SSC active flux and SILSO have a Pearson correlation $r = 0.838$. Comparing active regions directly against DPD, SSC active unsigned flux and DPD whole-spot area also scale closely (log–log Pearson correlation $r = 0.810$ across 275 disc-interior HARPs).

One practical caveat stands out in Figure 3: SSC withholds magnetic models when a HARP patch has incomplete magnetogram coverage near the limb. On 15 active dates in the 27-day series, every region on the disc was withheld; those dates must be treated as **missing data** rather than zero magnetic flux, unlike genuinely spotless discs. Full missing-data accounting is saved in the [audit JSON](../assets/cross-catalog-results.json).

## What we learn

SSC agrees closely with Debrecen and NOAA/SWPC on active-region coordinates and tracks the SILSO solar cycle well. Its absolute whole-spot areas sit below Debrecen (and near NOAA/SWPC) mainly because of the outer penumbral boundary and small pores, whereas umbral areas of large groups agree closely. Because every catalogue defines spot boundaries slightly differently, cross-catalogue comparisons establish consistency of trends rather than a single absolute standard.

[Download matched 66-group table (CSV)](../assets/cross-catalog-matched-groups.csv) · [Download complete statistics & audit (JSON)](../assets/cross-catalog-results.json) · [Download analysis & figure script (Python)](../assets/cross-catalog-analysis.py) · [27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv) · [212-rotation active-region table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- L. A. Balmaceda, S. K. Solanki, N. A. Krivova, & S. Foster (2009), [A homogeneous database of sunspot areas covering more than 130 years](https://doi.org/10.1029/2009JA014299), *J. Geophys. Res.* 114, A07104.
- F. Clette & L. Lefèvre (2015), SILSO World Data Center (2010–2025), [Sunspot Number Version 2.0](https://doi.org/10.24414/qnza-ac80), Royal Observatory of Belgium.
- D. H. Hathaway (2015), [The Solar Cycle](https://doi.org/10.1007/lrsp-2015-4), *Living Reviews in Solar Physics* 12, 4.
- T. Baranyi, L. Győri, & A. Ludmány (2016), [On-line Tools for Solar Data Compiled at the Debrecen Observatory and Their Extensions with the Greenwich Sunspot Data](https://arxiv.org/abs/1606.00669), *Solar Physics* 291, 3081–3102.
- L. Győri, A. Ludmány, & T. Baranyi (2017), [Comparative analysis of Debrecen sunspot catalogues](https://doi.org/10.1093/mnras/stw2667), *MNRAS* 465, 1259–1273.
- NOAA Space Weather Prediction Center (SWPC), *Solar Region Summaries (SRS)*, 2010–2025.

Observations courtesy of NASA/SDO and the HMI science team, Debrecen Heliophysical Observatory, NOAA/SWPC, and WDC-SILSO (Royal Observatory of Belgium).

[All case studies](index.md) · [← Two solar cycles: Butterfly diagram, Hale’s law, and Joy’s law](solar-cycles.md) · [Next → Sunspot group growth](noaa-13354-growth.md)
