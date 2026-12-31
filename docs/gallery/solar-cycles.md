# 1. Two solar cycles: Butterfly diagram, Hale’s law, and Joy’s law

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 212 scheduled Carrington-rotation magnetogram snapshots (27-day cadence; 208 valid dates, 4 unavailable; 1,046 numbered HARPs across 1,032 unique NOAA active regions) + 27 scheduled full-disc U-Net snapshots (216-day cadence; 26 valid dates, 1 unavailable) · `ssc 0.3.2.dev1`
>
> **SSC parameters evaluated:** `magnetic_structure.latitude_deg`, `longitude_deg`, `tilt_deg`, `polarity_separation_mm`, `active_unsigned_flux_mx` (plus equivalent flux columns).
>
> **Status:** Optional `magnetic_structure` diagnostics are **experimental**; photospheric LOS-derived fluxes carry viewing-angle caveats (`mu >= 0.8` recommended; see [Known issues](../KNOWN_ISSUES.md#geometry-and-magnetic-field-conventions)).

What happens if we run SSC at regular intervals across nearly 16 years of SDO/HMI magnetograms? The resulting active-region catalogue reveals familiar patterns of solar activity: active-region belts drift towards the equator, magnetic polarities reverse between cycles, and the average tilt of bipolar regions increases with latitude. These patterns offer useful checks on SSC's coordinate transforms and magnetic-structure measurements.

See [Area, coordinates, and magnetic flux](../science/measurements.md) and [Magnetic structure and potential fields](../POTENTIAL.md) for measurement definitions.

## Sampling across two solar cycles

We sampled SDO/HMI line-of-sight magnetograms and numbered HARP active-region patches every 27 days (once per solar Carrington rotation) from May 2010 through December 2025: 212 scheduled dates spanning Solar Cycles 24 and 25. Of those 212 scheduled dates, 208 had valid HMI inputs (20 spotless discs and 188 active-region dates, of which 15 had all regions withheld near the limb; 4 scheduled dates had unavailable HMI inputs). For the sunspot-area overlay in Figure 1, 26 of 27 scheduled 216-day full-disc U-Net snapshots were valid (21 with detected spots, 5 spotless).

## Spörer’s butterfly diagram and solar-cycle timing

![SSC magnetic butterfly diagram and solar-cycle evolution across 212 scheduled snapshots.](../assets/solar-cycles-butterfly.svg)

*Figure 1. Top: Heliographic latitude of each active region (HARP patch centre) over time; marker size indicates active unsigned magnetic flux and colour indicates leading magnetic polarity (grey marks near-limb or unipolar regions). Bottom: The solar cycle tracked with two measurements: total active-region unsigned magnetic flux across the disc (13-rotation running mean, left axis) and total U-Net sunspot area across the disc (right axis; the U-Net sampling cadence is much sparser, with 26 valid snapshots across the 16 years, so its curve is not as smooth as the 27-day flux series).*

The two butterfly wings are clearly visible. Average absolute latitude drifts towards the equator at **1.63° per year in Cycle 24** and **1.96° per year in Cycle 25**. The smoothed magnetic flux reaches a minimum in November 2019, close to the official December 2019 solar minimum ([Hathaway 2015](https://doi.org/10.1007/lrsp-2015-4)).

## Hale’s polarity law across hemispheres and cycles

![Leading-polarity reversal and anti-Hale fraction by magnetic flux.](../assets/solar-cycles-hale.svg)

*Figure 2. Left: Percentage of balanced bipolar active regions ($N = 427$) whose leading polarity is positive or negative, grouped by hemisphere and solar cycle. Right: Percentage of anti-Hale regions (regions with reversed leading polarity) binned by active unsigned magnetic flux ($N = 501$), compared with published solar-cycle averages.*

Under Hale's polarity law ([Hale et al. 1919](https://doi.org/10.1086/142452)), the leading magnetic polarity of bipolar active regions is opposite in the northern and southern hemispheres and reverses from one solar cycle to the next. To test whether SSC recovers this reversal, we selected bipolar active regions within 60° of central meridian and assigned them to Cycle 24 or Cycle 25 by date (splitting the 2019–2020 overlap at 16° latitude).

Among 427 well-balanced bipolar regions (latitude at least 3°, polarity separation at least 10 Mm, and flux imbalance within ±0.5), **96.0%** follow Hale's law across all four hemisphere–cycle combinations, switching polarity cleanly between Cycles 24 and 25 in both hemispheres.

A small fraction of active regions always disobey Hale's law: known as **anti-Hale regions**, where the leading and following polarities are reversed. Including less balanced bipoles ($N = 501$) so weaker regions are well represented, the right panel shows how the percentage of anti-Hale regions varies with magnetic flux. As reported in published solar-cycle studies ([Wang & Sheeley 1989](https://doi.org/10.1007/BF00146521); [Li & Ulrich 2012](https://doi.org/10.1088/0004-637X/758/2/115); McClintock, Norton, & Li 2014), smaller, weaker regions are more likely to be anti-Hale, and the anti-Hale percentage generally falls as magnetic flux increases (with larger uncertainty in the highest-flux bin, which contains fewer regions).

## Joy’s tilt law

![Individual SSC tilts, binned Joy-law means, and hemispheric tilt distributions.](../assets/solar-cycles-joy.svg)

*Figure 3. Left: Joy tilt angle $\gamma = -\operatorname{sign}(\lambda)\cdot\text{tilt\_deg}$ versus absolute heliographic latitude $|\lambda|$ for the 410 Hale-obeying balanced regions, showing binned means with standard errors, SSC's sine fit, and Stenflo & Kosovichev (2012). Right: Raw `magnetic_structure.tilt_deg` distributions in the northern and southern hemispheres.*

Joy's law states that the leading polarity of a bipolar active region lies closer to the solar equator than the following polarity, with the average tilt increasing towards higher latitudes. Because individual regions vary widely, the relationship emerges only as a population average.

Fitting SSC's native `magnetic_structure.tilt_deg` across the 410 Hale-obeying regions gives

$$
\gamma = (24.7 \pm 3.3)^\circ \sin|\lambda|,
$$

somewhat shallower than the $32.1^\circ \sin|\lambda|$ reported by [Stenflo & Kosovichev (2012)](https://doi.org/10.1088/0004-637X/745/2/129) for SOHO/MDI magnetograms. Raw tilts mirror cleanly across the equator, averaging **−6.3° in the northern hemisphere** and **+6.7° in the southern hemisphere**, while 32% of individual regions have anti-Joy tilts.

## What we learn

Across nearly 16 years of 27-day SDO/HMI magnetogram snapshots, SSC reproduces the major population-level magnetic patterns of Solar Cycles 24 and 25: equatorward butterfly drift, solar-minimum timing, Hale's hemispheric polarity reversal, and Joy's latitude-dependent tilt. Because this is a sparse, population-level active-region check, it verifies SSC's coordinate conventions and magnetic-structure measurements rather than day-to-day active-region evolution.

[Download the 212-rotation active-region table (CSV)](../assets/solar-cycles-regions.csv) · [Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv)

**References.**
- G. E. Hale, F. Ellerman, S. B. Nicholson, & A. H. Joy (1919), [The Magnetic Polarity of Sun-Spots](https://doi.org/10.1086/142452), *ApJ* 49, 153.
- Y.-M. Wang & N. R. Sheeley Jr. (1989), [Average properties of bipolar magnetic regions during sunspot cycle 21](https://doi.org/10.1007/BF00146521), *Solar Physics* 124, 81–100.
- J. O. Stenflo & A. G. Kosovichev (2012), [Bipolar Magnetic Regions on the Sun: Global Analysis of the SOHO/MDI Data Set](https://doi.org/10.1088/0004-637X/745/2/129), *ApJ* 745, 129.
- J. Li & R. K. Ulrich (2012), [Long-Term Measurements of Sunspot Magnetic Tilt Angles](https://doi.org/10.1088/0004-637X/758/2/115), *ApJ* 758, 115.
- B. H. McClintock, A. A. Norton, & J. Li (2014), Re-examining sunspot tilt angle to include anti-Hale statistics, *ApJ* 797, 130.
- D. H. Hathaway (2015), [The Solar Cycle](https://doi.org/10.1007/lrsp-2015-4), *Living Reviews in Solar Physics* 12, 4.

Observations courtesy of NASA/SDO and the HMI science team.

---

[All case studies](index.md) · [Next → Tracking the solar cycle against WDC-SILSO](silso-cycle.md)
