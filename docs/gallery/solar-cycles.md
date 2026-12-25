# 1. Two solar cycles: Butterfly diagram, Hale’s law, and Joy’s law

> **Dataset:** May 2010 – December 2025 (Solar Cycles 24 & 25) · 212 Carrington-rotation snapshots (1,046 numbered HARPs; 1,032 unique NOAA active regions) + 27 full-SSC U-Net snapshots (466 whole spots, 419 umbrae) · `ssc 0.3.2.dev1`
>
> **SSC parameters evaluated:** `magnetic_structure.latitude_deg`, `longitude_deg`, `tilt_deg`, `active_unsigned_flux_mx`, and spot `lat_deg`, `lcm_deg`, `mu`, `area_msh`, `signed_flux_mx`, `umbra_fraction`, `umbra_count` (plus equivalent area and flux columns).

What happens if we run SSC at regular intervals across nearly 16 years of observations? The resulting catalogue reveals familiar patterns of solar activity: sunspot belts move towards the equator, magnetic polarities reverse between cycles, and the average tilt of bipolar regions changes with latitude. These patterns offer useful checks on SSC's coordinates, magnetic measurements and spot masks.

See [Area, coordinates, and magnetic flux](../science/measurements.md) and [Magnetic structure and potential fields](../POTENTIAL.md) for measurement definitions.

## Sampling across two solar cycles

We sampled SDO/HMI from May 2010 to December 2025 at two cadences to keep runtime and downloads manageable:

- **Magnetic active regions (every 27 days, 212 dates):** Measured from HMI line-of-sight magnetograms and HARP patches. Used here for the **butterfly diagram, magnetic flux cycle, Hale's law, and Joy's law**.
- **Segmented sunspots (every 216 days, 27 dates):** Adds HMI continuum images and SSC's U-Net and K-means segmentation to outline whole spots and umbrae. Used here for the **sunspot area cycle, spot-level Hale check, and umbra-to-whole-spot ratio**.

## Spörer’s butterfly diagram and solar-cycle timing

![SSC magnetic butterfly diagram and solar-cycle evolution across 212 scheduled snapshots.](../assets/solar-cycles-butterfly.svg)

*Figure 1. Top: Heliographic latitude of each active region (HARP patch centre) over time; marker size indicates active unsigned magnetic flux and colour indicates leading magnetic polarity (grey marks near-limb or unipolar regions). Bottom: The solar cycle tracked with two measurements — total active-region unsigned magnetic flux across the disc (13-rotation running mean, left axis, from the 27-day series) and total U-Net sunspot area across the disc (right axis, from the 26 valid snapshots of the 216-day series).*

The two butterfly wings are clearly visible. Average absolute latitude drifts towards the equator at **1.63° per year in Cycle 24** and **1.96° per year in Cycle 25** in the active-region sample, with the smaller U-Net sunspot catalogue showing a similar drift. The smoothed magnetic flux reaches a minimum in November 2019, close to the official December 2019 solar minimum ([Hathaway 2015](https://doi.org/10.1007/lrsp-2015-4)), and the U-Net sunspot areas follow the same rise and fall across both cycles.

## Hale’s polarity law across hemispheres and cycles

![Leading-polarity reversal and anti-Hale fraction by magnetic flux.](../assets/solar-cycles-hale.svg)

*Figure 2. Left: Percentage of balanced bipolar active regions ($N = 427$) whose leading polarity is positive or negative, grouped by hemisphere and solar cycle. Right: Percentage of anti-Hale regions (regions with reversed leading polarity) binned by active unsigned magnetic flux ($N = 501$), compared with published solar-cycle averages.*

Under Hale's polarity law, the leading magnetic polarity of bipolar active regions is opposite in the northern and southern hemispheres and reverses from one solar cycle to the next. To test whether SSC recovers this reversal, we selected bipolar active regions within 60° of central meridian and assigned them to Cycle 24 or Cycle 25 by date (splitting the 2019–2020 overlap at 16° latitude).

Among 427 well-balanced bipolar regions (latitude at least 3°, polarity separation at least 10 Mm, and flux imbalance within ±0.5), **96.0%** follow Hale's law across all four hemisphere–cycle combinations, switching polarity cleanly between Cycles 24 and 25 in both hemispheres.

A small fraction of active regions always disobey Hale's law — known as **anti-Hale regions**, where the leading and following polarities are reversed. Including less balanced bipoles ($N = 501$) so weaker regions are well represented, the right panel shows how the percentage of anti-Hale regions varies with magnetic flux. As reported in published solar-cycle studies ([Wang & Sheeley 1989](https://doi.org/10.1007/BF00146521); [Li & Ulrich 2012](https://doi.org/10.1088/0004-637X/758/2/115); McClintock, Norton, & Li 2014), smaller, weaker regions are more likely to be anti-Hale, and the anti-Hale percentage generally falls as magnetic flux increases (with larger uncertainty in the highest-flux bin, which contains fewer regions). As an independent spot-level check on the 216-day U-Net series, 31 of 33 bipolar sunspot groups (93.9%) also follow Hale's law using spot-mask fluxes and positions alone.

## Joy’s tilt law

![Individual SSC tilts, binned Joy-law means, and hemispheric tilt distributions.](../assets/solar-cycles-joy.svg)

*Figure 3. Left: Joy tilt angle $\gamma = -\operatorname{sign}(\lambda)\cdot\text{tilt\_deg}$ versus absolute heliographic latitude $|\lambda|$ for the 410 Hale-obeying balanced regions, showing binned means with standard errors, SSC's sine fit, and Stenflo & Kosovichev (2012). Right: Raw `magnetic_structure.tilt_deg` distributions in the northern and southern hemispheres.*

Joy's law states that the leading polarity of a bipolar active region lies closer to the solar equator than the following polarity, with the average tilt increasing towards higher latitudes. Because individual regions vary widely, the relationship emerges only as a population average.

Fitting SSC's native `magnetic_structure.tilt_deg` across the 410 Hale-obeying regions gives

$$
\gamma = (24.7 \pm 3.3)^\circ \sin|\lambda|,
$$

somewhat shallower than the $32.1^\circ \sin|\lambda|$ reported by [Stenflo & Kosovichev (2012)](https://doi.org/10.1088/0004-637X/745/2/129) for SOHO/MDI magnetograms. Raw tilts mirror cleanly across the equator, averaging **−6.3° in the northern hemisphere** and **+6.7° in the southern hemisphere**, while 32% of individual regions have anti-Joy tilts.

## Umbra-to-whole-spot ratio across Cycles 24 & 25

![Umbra fraction against spot size and comparison of area-weighted fractions between cycles.](../assets/solar-cycles-umbra.svg)

*Figure 4. Left: Umbra-to-whole-spot area fraction (`umbra_fraction`) versus whole-spot area for 209 resolved spots within viewing cosine $\mu \ge 0.5$, with binned medians and interquartile ranges. Right: Area-weighted umbra fractions by spot size and solar cycle, compared with historical white-light plate catalogues.*

Using the 216-day U-Net sunspot series, we checked how the fraction of a sunspot's area occupied by its dark umbra (`umbra_fraction`) varies with spot size and across both cycles. Larger spots devote a smaller share of their area to the umbra, with no statistically significant centre-to-limb trend detected above 20 millionths of a solar hemisphere (MSH; $p = 0.25$, 55 spots).

For large spots (at least 100 MSH, 22 spots combined), SSC measures area-weighted umbra fractions of **0.211 in Cycle 24** and **0.222 in Cycle 25** (0.217 combined). That sits within the range of high-resolution continuum studies (Brandt et al. 1990; Martínez Pillet et al. 1993) and above historical photographic plate catalogues such as RGO and Kodaikanal (0.14–0.17; [Hathaway 2013](https://doi.org/10.1007/s11207-013-0291-y); [Jha et al. 2019](https://doi.org/10.1007/s11207-019-1462-2)) — a methodological offset explored further in [Case Study 2](cross-catalog.md).

## What we learn

Across nearly 16 years of SDO/HMI data, SSC reproduces the major population-level patterns of Solar Cycles 24 and 25: equatorward butterfly drift, solar-minimum timing, Hale's hemispheric polarity reversal, Joy's latitude-dependent tilt, and the size dependence of the umbral area fraction. Because these are sparse, population-level checks, they verify SSC's coordinate conventions, magnetic polarities, and broad segmentation behaviour rather than the accuracy of individual spot boundaries or day-to-day active-region evolution.

[Download the 212-rotation region table (CSV)](../assets/solar-cycles-regions.csv) · [Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv)

**References.**
- G. E. Hale, F. Ellerman, S. B. Nicholson, & A. H. Joy (1919), [The Magnetic Polarity of Sun-Spots](https://doi.org/10.1086/142452), *ApJ* 49, 153.
- Y.-M. Wang & N. R. Sheeley Jr. (1989), [Average properties of bipolar magnetic regions during sunspot cycle 21](https://doi.org/10.1007/BF00146521), *Solar Physics* 124, 81–100.
- P. N. Brandt, W. Schmidt, & M. Steinegger (1990), On the umbra-penumbra area ratio of sunspots, *Solar Physics* 129, 191–194.
- V. Martínez Pillet, F. Moreno-Insertis, & M. Vázquez (1993), The distribution of sunspot decay rates, *A&A* 274, 521–532.
- J. O. Stenflo & A. G. Kosovichev (2012), [Bipolar Magnetic Regions on the Sun: Global Analysis of the SOHO/MDI Data Set](https://doi.org/10.1088/0004-637X/745/2/129), *ApJ* 745, 129.
- J. Li & R. K. Ulrich (2012), [Long-Term Measurements of Sunspot Magnetic Tilt Angles](https://doi.org/10.1088/0004-637X/758/2/115), *ApJ* 758, 115.
- D. H. Hathaway (2013), [A Curious History of Sunspot Penumbrae](https://doi.org/10.1007/s11207-013-0291-y), *Solar Physics* 286, 347–356.
- B. H. McClintock, A. A. Norton, & J. Li (2014), Re-examining sunspot tilt angle to include anti-Hale statistics, *ApJ* 797, 130.
- D. H. Hathaway (2015), [The Solar Cycle](https://doi.org/10.1007/lrsp-2015-4), *Living Reviews in Solar Physics* 12, 4.
- V. M. S. Carrasco, J. M. Vaquero, R. M. Trigo, & M. C. Gallego (2018), [A Curious History of Sunspot Penumbrae: An Update](https://doi.org/10.1007/s11207-018-1328-z), *Solar Physics* 293, 104.
- B. K. Jha, S. Mandal, & D. Banerjee (2019), [Study of Sunspot Penumbra to Umbra Area Ratio Using Kodaikanal White-Light Digitised Data](https://doi.org/10.1007/s11207-019-1462-2), *Solar Physics* 294, 72.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [Next → Cross-catalogue comparison: Debrecen, NOAA/SWPC, and WDC-SILSO](cross-catalog.md)
