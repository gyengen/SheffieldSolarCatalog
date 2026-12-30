# 2. Tracking the solar cycle against WDC-SILSO

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 27 U-Net sunspot snapshots (26 valid dates) + 212 scheduled Carrington-rotation active-region snapshots (208 valid dates: 193 valid magnetic dates and 15 all-withheld dates; 4 scheduled slots unavailable) compared against WDC-SILSO daily Sunspot Number V2.0 (2010–2025) and Debrecen DPD (275 disc-interior HARP pairs, 2010–2018) · `ssc 0.3.2.dev1`
>
> **SSC parameters evaluated:** `area_msh`, `active_unsigned_flux_mx`, and observation/region identifiers.
>
> **Status:** SSC active-region magnetic flux diagnostics are **experimental** (see [Known issues](../KNOWN_ISSUES.md#geometry-and-magnetic-field-conventions)).

Can SSC's full-disc sunspot area and active-region magnetic flux track the international benchmark of solar activity, the **WDC-SILSO daily Sunspot Number V2.0** ([Clette & Lefèvre 2015](https://doi.org/10.24414/qnza-ac80)), across Solar Cycles 24 and 25?

We match the 27-day active-region magnetic series and 216-day U-Net sunspot series by UTC date to the SILSO daily sunspot number, and add a direct active-region flux comparison against Debrecen DPD whole-spot areas (2010–2018; [Baranyi, Győri, & Ludmány 2016](https://arxiv.org/abs/1606.00669)).

## Solar-cycle activity against WDC-SILSO

![SSC magnetic activity and sunspot area compared with the SILSO daily sunspot number.](../assets/cross-catalog-silso.svg)

*Figure 1. Left: 13-rotation running means of SSC active unsigned magnetic flux and the WDC-SILSO daily sunspot number across Cycles 24 and 25. Right: Individual matched dates; red crosses mark 15 active dates where all magnetic regions were withheld near the limb (plotted on the baseline to distinguish them from genuine zeros). In the figure legend, "13-CR" denotes a 13-Carrington-rotation (~1-year) running mean, "Tier-1" refers to the 27-day active-region magnetic series, and "Tier-2" refers to the 216-day full-disc U-Net sunspot series.*

Both SSC's full-disc sunspot area and its active-region magnetic flux follow the WDC-SILSO solar cycle closely:

- **Sunspot area vs. SILSO:** Across the 26 valid U-Net snapshots, total SSC whole-spot area and the daily SILSO sunspot number have a Pearson correlation $r = 0.898$.
- **Active magnetic flux vs. SILSO:** Across 193 valid magnetic dates (including genuinely spotless discs), total SSC active unsigned flux and the daily SILSO sunspot number have a Pearson correlation $r = 0.838$.
- **Active magnetic flux vs. Debrecen DPD area:** Comparing individual active regions directly against DPD (275 disc-interior HARPs in 2010–2018), SSC active unsigned flux scales with DPD whole-spot area at log–log Pearson correlation $r = 0.810$.

One practical caveat stands out in the right panel of Figure 1: SSC withholds magnetic models when a HARP patch has incomplete magnetogram coverage near the solar limb. On 15 active dates in the 27-day series, every region on the disc was withheld; those dates must be treated as **missing data** rather than zero magnetic flux, unlike genuinely spotless discs. Full missing-data accounting is saved in the [audit JSON](../assets/cross-catalog-results.json).

## What we learn

SSC's full-disc sunspot area and active-region magnetic flux both trace the rise, minimum, and peak of Solar Cycles 24 and 25 in step with WDC-SILSO V2.0. Because sunspot number, spot area, and magnetic flux measure distinct physical aspects of the solar cycle ([Hathaway 2015](https://doi.org/10.1007/lrsp-2015-4)), and because magnetic time series can have withheld near-limb regions, they should be treated as complementary cycle indicators with explicit missing-data handling rather than interchangeable quantities.

[Download complete statistics & audit (JSON)](../assets/cross-catalog-results.json) · [Download analysis & figure script (Python)](../assets/cross-catalog-analysis.py) · [27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv) · [212-rotation active-region table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- F. Clette & L. Lefèvre (2015), SILSO World Data Center (2010–2025), [Sunspot Number Version 2.0](https://doi.org/10.24414/qnza-ac80), Royal Observatory of Belgium.
- D. H. Hathaway (2015), [The Solar Cycle](https://doi.org/10.1007/lrsp-2015-4), *Living Reviews in Solar Physics* 12, 4.
- T. Baranyi, L. Győri, & A. Ludmány (2016), [On-line Tools for Solar Data Compiled at the Debrecen Observatory and Their Extensions with the Greenwich Sunspot Data](https://arxiv.org/abs/1606.00669), *Solar Physics* 291, 3081–3102.

Observations courtesy of NASA/SDO and the HMI science team, WDC-SILSO (Royal Observatory of Belgium), and Debrecen Heliophysical Observatory.

---

[All case studies](index.md) · [← Two solar cycles: Butterfly diagram, Hale’s law, and Joy’s law](solar-cycles.md) · [Next → Cross-catalogue comparison: Debrecen and NOAA/SWPC](cross-catalog.md)
