# 1. Two solar cycles: Butterfly diagram, Hale’s law, and Joy’s law

**May 2010 – December 2025 (Solar Cycles 24 & 25)** · 212 Carrington-rotation snapshots (1,046 numbered HARPs; 1,032 unique NOAA active regions) + 27 full-SSC U-Net snapshots (466 whole spots, 419 umbrae) · `ssc 0.3.2.dev1`

**SSC parameters evaluated:** `magnetic_structure.latitude_deg`, `longitude_deg`, `tilt_deg`, `active_unsigned_flux_mx`, and spot `lat_deg`, `lcm_deg`, `mu`, `area_msh`, `signed_flux_mx`, `umbra_fraction`, `umbra_count` (plus equivalent area and flux columns).

In the figures and text, r denotes the Pearson correlation coefficient and ρ the Spearman rank correlation coefficient, where used.

What happens if we run SSC at regular intervals across nearly 16 years of observations? The resulting catalogue reveals familiar patterns of solar activity: sunspot belts move towards the equator, magnetic polarities reverse between cycles, and the average tilt of bipolar regions changes with latitude. These patterns offer useful checks on SSC's coordinates, magnetic measurements and spot masks.

See [Area, coordinates, and magnetic flux](../science/measurements.md) and [Magnetic structure and potential fields](../POTENTIAL.md) for measurement definitions.

## A pre-registered 15.7-year sampling plan

We fixed a 27-day cadence from May 2010 through December 2025 (212 scheduled slots at 12:00 TAI, with a deterministic ±1–12 hour fallback for non-nominal HMI quality), using HMI magnetograms and numbered HARPs. Every eighth slot (27 snapshots, 216 days apart) also used SSC's full U-Net and K-means segmentation. The data contain 20 confirmed spotless discs and four data gaps; the latter are missing observations, not zeros. On active dates, 141 slots have partially withheld magnetic regions and 15 have all regions withheld. See the [withholding audit in Case Study 2](cross-catalog.md#solar-cycle-consistency-with-wdc-silso-v20-and-missing-magnetic-data-audit).

## Spörer’s butterfly diagram and solar-cycle timing

![SSC magnetic butterfly diagram and solar-cycle evolution across 212 scheduled snapshots.](../assets/solar-cycles-butterfly.svg)

*Figure 1. Top: Region latitude against time; marker size indicates measured active unsigned flux and colour indicates leading polarity (grey denotes near-limb or unipolar regions). Bottom: The 13-rotation smoothed flux series and sunspot areas from the 26 valid U-Net snapshots. The flux panel is the original series; the missing-data treatment is explored below and in Case Study 2.*

The two butterfly wings are clearly visible. Average absolute latitude decreases by **1.63° per year in Cycle 24** and **1.96° per year in Cycle 25** in the magnetic-region sample. The smaller spot catalogue shows a similar drift. The smoothed flux reaches a minimum in November 2019, close to the official December 2019 solar minimum ([Hathaway 2015](https://doi.org/10.1007/lrsp-2015-4) provides background on the cycle).

The 26 matched area and flux snapshots have a correlation of $r = 0.85$, rising to $0.97$ when both quantities are restricted to the same non-withheld HARPs. They trace the same broad activity cycle, but measure different things. With all-withheld dates treated as missing, the Cycle 25 flux peak is about 1.29 times Cycle 24's peak; the disc-interior-only comparison gives 1.25. These are sample-based activity estimates, not complete full-disc flux measurements. Separate internal checks on all 466 spots found complete valid flux coverage, World Coordinate System (WCS) alignment below 6.5 × 10⁻¹⁰ pixels and agreement between SSC’s two area estimators within 4.1 × 10⁻⁵ relative difference. These checks do not measure segmentation accuracy.

## Hale’s polarity law across hemispheres and cycles

![Leading-polarity reversal and anti-Hale fraction by magnetic flux.](../assets/solar-cycles-hale.svg)

*Figure 2. Left: Leading polarity by hemisphere and cycle for 427 balanced bipolar regions. Right: Anti-Hale fractions across flux bins for 501 bipoles (without the flux-imbalance cut), with published reference levels and sampling uncertainty.*

Regions were assigned to cycles using time and latitude (before 2019: Cycle 24; from 2021: Cycle 25; in the overlap, absolute latitude at least 16°: Cycle 25; otherwise Cycle 24). The broader disc-interior sample comprises 510 bipolar regions within 60° of central meridian; restricting to absolute latitude at least 3° and polarity separation at least 10 Mm (where 1 Mm = 1,000 km) yields 501 regions, and adding an absolute active flux imbalance of no more than 0.5 yields the 427 balanced regions. The expected polarity reversal appears in both hemispheres. **96.0%** of balanced bipoles follow Hale's law (427 regions), compared with 92.9% of the broader 510-region sample. The result is consistent with published estimates for differently selected samples ([Wang & Sheeley 1989](https://doi.org/10.1007/BF00146521); [Li & Ulrich 2012](https://doi.org/10.1088/0004-637X/758/2/115); McClintock, Norton, & Li 2014).

The anti-Hale fraction generally falls with increasing flux, although the highest-flux bin rises again and has large uncertainty. Using only spot-catalogue fluxes and positions, 31 of 33 bipolar spot groups follow Hale's law. These checks are useful for assessing polarity and coordinate conventions, not for classifying every region.

## Joy’s tilt law from native `magnetic_structure.tilt_deg`

![Individual SSC tilts, binned Joy-law means, and hemispheric tilt distributions.](../assets/solar-cycles-joy.svg)

*Figure 3. Left: Individual tilts of 410 balanced, Hale-obeying regions, binned means with standard errors, and SSC's sine fit compared with Stenflo & Kosovichev (2012). Right: Raw tilt distributions by hemisphere.*

Joy's law describes the **average** tilt of bipolar regions. Individual tilts vary widely, as the figure shows. SSC's fit is

$$
\gamma = (24.7 \pm 3.3)^\circ \sin|\lambda|,
$$

somewhat shallower than the $32.1^\circ \sin|\lambda|$ reported by [Stenflo & Kosovichev (2012)](https://doi.org/10.1088/0004-637X/745/2/129). The northern and southern mean raw tilts are −6.3° and +6.7°, respectively, while 32% of individual regions have anti-Joy tilts. The broad scatter is expected in a population relationship; the direction of the mean trend and hemispheric sign are the useful sanity checks here.

## Umbra-to-whole-spot ratio (`umbra_fraction`) across Cycles 24 & 25

![Umbra fraction against spot size and comparison of area-weighted fractions between cycles.](../assets/solar-cycles-umbra.svg)

*Figure 4. Left: Umbra fraction in 209 resolved spots (viewing cosine $\mu \ge 0.5$), with binned medians and interquartile ranges. Right: Area-weighted umbra fractions by size and cycle.*

Larger spots tend to devote a smaller fraction of their area to the dark umbra. For spots above 100 millionths of a solar hemisphere (MSH), SSC finds area-weighted fractions of **0.211 and 0.222** in Cycles 24 and 25 (22 spots combined). These values are similar in this sample, but do not establish cycle-to-cycle invariance. For 55 spots above 20 MSH no significant centre-to-limb trend was detected ($p = 0.25$). The combined large-spot value of 0.217 lies within the high-resolution continuum range (Brandt et al. 1990; Martínez Pillet et al. 1993) and above the historical photographic catalogue range of 0.14–0.17 ([Hathaway 2013](https://doi.org/10.1007/s11207-013-0291-y); [Jha et al. 2019](https://doi.org/10.1007/s11207-019-1462-2)). [Case Study 2](cross-catalog.md) explores possible methodological explanations.

For small spots, the two-class K-means split is particularly sensitive to intensity definitions; unresolved spots are not included in the resolved-umbra comparison.

## What we learn

SSC recovers the broad timing, latitude migration and magnetic polarity patterns of two solar cycles, as well as the expected average tilt and umbra-size relationships. The figures illustrate population behaviour, not the accuracy of individual spot measurements. The sparse cadence cannot resolve individual emergence or decay histories, or active-longitude migration. In magnetic time series, always distinguish withheld regions and missing data from genuine zero activity.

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
