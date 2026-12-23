# 5. Two solar cycles: Butterfly diagram, Hale’s law, and Joy’s law

**May 2010 – December 2025 (Solar Cycles 24 & 25)** · 212 Carrington-rotation snapshots (1,046 numbered HARPs; 1,032 unique NOAA active regions) + 27 full-SSC U-Net snapshots (466 whole spots, 419 umbrae) · `ssc 0.3.2.dev1`

Across an 11-year solar cycle, sunspots do not appear at random. They emerge in two mid-latitude belts that drift steadily toward the equator (**Spörer’s butterfly diagram**), pair up with opposite leading magnetic polarities in the northern and southern hemispheres that flip sign from one cycle to the next (**Hale’s polarity law**), tilt systematically with the leading polarity closer to the equator (**Joy’s law**), and keep a remarkably steady internal ratio between dark umbra and surrounding penumbra ([Hathaway 2015](https://doi.org/10.1007/lrsp-2015-4)).

Reproducing all four global solar-dynamo signatures across **15.7 years of SDO/HMI data** tests SSC’s coordinate conventions, active-region magnetic flux, tilt-angle sign conventions, U-Net sunspot segmentation, and K-means umbra refinement all at once—from Cycle 24’s rise through the December 2019 minimum to Cycle 25’s peak.

Read [3. Area, coordinates, and magnetic flux](../science/measurements.md) and [4. Magnetic structure and potential fields](../POTENTIAL.md) for the exact measurement definitions.

## A pre-registered 15.7-year sampling plan

To avoid cherry-picking convenient active regions or eras, we fixed a uniform **27-day cadence** (one synodic Carrington rotation, `12:00:00 TAI`) from **1 May 2010 to 31 December 2025** (**212 slots** in total), with a deterministic `±1h..±12h` fallback only when HMI reported non-nominal `QUALITY != 0` (needed on just 1 of 212 slots):

- **27-day magnetic-structure census (all 212 slots):** ran SSC’s magnetogram preparation, HARP alignment, orthographic remapping, and photospheric `magnetic_structure` ($h = 0\,\mathrm{Mm}$) across every numbered HARP on disc, plus a lightweight derived check of the signed east–west offset between active positive and negative centroids (`dx = x_pos − x_neg`, `+x` westward) on SSC’s exact $|B_{\mathrm{smooth}}| \ge 100\,\mathrm{G}$ active mask.
- **216-day full-SSC U-Net sub-grid (every 8th slot, 27 evenly spaced snapshots):** ran SSC’s complete reference U-Net whole-spot segmentation and K-means umbra refinement (`hmi.Ic_45s` + `hmi.m_45s` + `hmi.Mharp_720s`) to test spot-level `area_msh`, `lat_deg`, `lcm_deg`, `signed_flux_mx`, `umbra_fraction`, and `umbra_count`.

**Data-gap audit (never treat missing HARPs as zero).** Twenty-four slots initially returned zero numbered HARPs. Auditing every one of them against JSOC `hmi.Mharp_720s` separated **20 genuine solar-minimum spotless discs** (`2017–2021`, recorded as `0.0` flux and area) from **4 genuine data gaps**: three missing `hmi.Mharp_720s` timestamps (`2012-09-11`, `2022-11-24`, `2023-09-17`, two during SDO’s September eclipse season) and one date where JSOC recorded 14 active HARPs with unlinked `NOAA_AR == 0` (`2014-09-10`). Those four slots are retained as `NaN` gaps rather than zero measurements.

## Spörer’s butterfly diagram and solar-cycle timing

Across the 188 active 27-day slots, SSC measures **1,046 numbered HARPs** (**1,032 unique NOAA active regions**). Plotting their heliographic latitude (`magnetic_structure.latitude_deg`) against time, sized by `active_unsigned_flux_mx` and coloured by leading polarity, brings out both butterfly wings and the global polarity flip in one view.

![SSC magnetic butterfly diagram and solar-cycle evolution from May 2010 to December 2025, showing Cycle 24 and Cycle 25 equatorward drift, hemispheric polarity reversal, and U-Net sunspot area tracking active magnetic flux (r = 0.85).](../assets/solar-cycles-butterfly.svg)

*Figure 1. Top: SSC magnetic butterfly diagram across 212 Carrington rotations (1,046 numbered HARPs). Marker size scales with `active_unsigned_flux_mx`; colour shows leading polarity (navy = positive leads west, orange = negative leads west; grey = near-limb or unipolar HARPs). Bottom: 13-rotation (~1 yr) smoothed total active unsigned flux (navy curve, left axis) alongside full-SSC U-Net total disc sunspot area across 26 valid snapshots (orange stems, right axis, Pearson $r = 0.85$).*

- **Cycle timing and amplitude:** The 13-rotation smoothed active flux peaks in **December 2013** for Cycle 24 (`5.39 × 10²² Mx`, `7.4` numbered ARs/disc), bottoms out in **November 2019** (`1.60 × 10²⁰ Mx`, `0.23` ARs/disc—within one solar rotation of the official December 2019 Cycle 24/25 minimum), and reaches a ~23% stronger Cycle 25 peak in **March 2024** (`6.63 × 10²² Mx`, `8.2` ARs/disc).
- **Equatorward drift (Spörer’s law):** Mean $|\lambda|$ migrates steadily equatorward at **$-1.63 \pm 0.11\,^\circ/\mathrm{yr}$** in Cycle 24 ($r = -0.51$, $p = 1.6 \times 10^{-39}$, $N = 569$; dropping from `19.1°` early in the cycle to `7.1°` near minimum) and **$-1.96 \pm 0.21\,^\circ/\mathrm{yr}$** in Cycle 25 ($r = -0.39$, $p = 4.0 \times 10^{-19}$, $N = 476$; `23.2°` down to `14.6°` by late 2025). Independent spot-level `catalog.lat_deg` from the 27 U-Net snapshots reproduces the same drift (`-1.53 ± 0.23 °/yr` in Cycle 24; `-2.32 ± 0.39 °/yr` in Cycle 25).
- **Sunspot area tracks magnetic flux:** Across the 26 valid U-Net snapshots, full-disc U-Net sunspot area (`area_msh`) correlates strongly with active magnetic flux (**Pearson $r = 0.847$**, $p = 4.8 \times 10^{-8}$; Spearman $\rho = 0.846$). Across all 466 segmented spots, WCS continuum–magnetogram alignment stays below `6.5 × 10⁻¹⁰ px`, `flux_valid_fraction == 1.0` on every spot, and Jacobian vs. spherical-corner `area_disagreement` never exceeds `4.1 × 10⁻⁵` (`0.004%`).

## Hale’s polarity law across hemispheres and cycles

In Cycle 24, standard Hale regions have **negative leading (westward) polarity in the North** and **positive leading polarity in the South**. In Cycle 25, both hemispheres flip sign. Assigning cycles using a pre-registered time–latitude boundary (`< 2019.0` = Cycle 24, `>= 2021.0` = Cycle 25, and $|\lambda| \ge 16^\circ$ during the `2019–2021` overlap = Cycle 25):

![Hale polarity reversal across all four cycle-hemisphere quadrants (96.0% Hale-obeying overall; 93.9% from native spot-level catalog measurements) and anti-Hale fraction decreasing with active unsigned magnetic flux.](../assets/solar-cycles-hale.svg)

*Figure 2. Left: Share of balanced bipolar active regions ($N = 427$; $|\mathrm{lon}| \le 60^\circ$, $|\lambda| \ge 3^\circ$, $d \ge 10\,\mathrm{Mm}$, $|\text{active imbalance}| \le 0.5$) with positive versus negative leading polarity across all four Cycle × Hemisphere quadrants (`94.9%–97.8%` Hale-obeying; `96.0%` overall). Right: Anti-Hale fraction binned by `active_unsigned_flux_mx` ($N = 501$) compared against published reference bands from Wang & Sheeley (1989), Stenflo & Kosovichev (2012), and Li & Ulrich (2012).*

- **Magnetogram active-mask bipoles:** With zero quality cuts beyond $|\mathrm{lon}| \le 60^\circ$ ($N = 510$), **`92.9%`** obey Hale’s law (**`7.1 ± 1.1%` anti-Hale**, right beside [Li & Ulrich 2012](https://doi.org/10.1088/0004-637X/758/2/115) and McClintock et al. 2014 at ~8%). Restricting to balanced bipolar regions ($N = 427$) yields **`96.0%` Hale-obeying (`4.0 ± 0.9%` anti-Hale)**—matching [Wang & Sheeley (1989)](https://doi.org/10.1007/BF00146521) (`4.4%`) and [Stenflo & Kosovichev (2012)](https://doi.org/10.1088/0004-637X/745/2/129) (`~4%`) within uncertainty. Restricting further to single-NOAA HARPs (`NOAA_NUM == 1`, $N = 314$) gives an almost identical **`96.2%`** (`3.8 ± 1.1%` anti-Hale).
- **Genuine anti-Hale active regions & flux trend:** The 17 anti-Hale regions in the balanced sample include famous reverse-polarity flare producers such as **NOAA 11429** (`2012-03-06`, $\Phi = 4.15 \times 10^{22}\,\mathrm{Mx}$) and **NOAA 14274** (`2025-11-08`, $\Phi = 4.26 \times 10^{22}\,\mathrm{Mx}$). Just as [Stenflo & Kosovichev (2012, Fig. 7)](https://doi.org/10.1088/0004-637X/745/2/129) observed on SOHO/MDI, the anti-Hale fraction falls as region flux grows: from **`8.8 ± 2.2%`** (`< 3 × 10²¹ Mx`) to **`6.5 ± 1.8%`** (`3 × 10²¹–10²² Mx`) to **`2.7 ± 1.6%`** (`1–3 × 10²² Mx`).
- **Native spot-level check (`catalog.csv`):** Using *only* native SSC spot-level `signed_flux_mx` and `lcm_deg` (which increases westward) across the 33 bipolar sunspot groups in the 27 U-Net snapshots yields **`31 / 33 = 93.9%` Hale-obeying**, with **`90.0%` (`27 / 30`)** head-to-head polarity agreement against the active-mask magnetogram centroids. Spot-level Hale testing covers only the ~27% of HARPs that contain visible sunspots of *both* polarities (unipolar leading spots with diffuse trailing plage lack a trailing spot mask); `magnetic_structure.tilt_deg` is intentionally undirected (`[-90°, 90°)`) for Joy’s law rather than storing a separate directed-polarity column.

## Joy’s tilt law from native `magnetic_structure.tilt_deg`

In SSC’s local tangent plane (`+x` west, `+y` north), an equatorward-shifted leading polarity produces **negative `tilt_deg` in the northern hemisphere** and **positive `tilt_deg` in the southern hemisphere** regardless of solar cycle, so Joy’s tilt angle is directly $\gamma_{\mathrm{Joy}} = -\operatorname{sign}(\lambda)\,\mathrm{tilt\_deg}$.

![Joy's tilt law from native SSC magnetic_structure.tilt_deg (gamma = (24.7 +/- 3.3) deg sin|lat|, N = 410) and hemispheric sign symmetry of raw tilt_deg (North mean -6.3 deg, South mean +6.7 deg).](../assets/solar-cycles-joy.svg)

*Figure 3. Left: Joy tilt angle $\gamma = -\operatorname{sign}(\lambda)\,\mathrm{tilt\_deg}$ versus absolute latitude $|\lambda|$ for the 410 Hale-obeying balanced bipolar ARs. Navy squares show latitude-binned means ± SEM; the solid orange curve is SSC’s unbinned sine fit $\gamma = (24.7 \pm 3.3)^\circ \sin|\lambda|$; the dashed purple curve is Stenflo & Kosovichev (2012)’s $32.1^\circ \sin|\lambda|$. Right: Raw SSC `tilt_deg` distributions in the North (`mean -6.3°`) and South (`mean +6.7°`) hemispheres.*

- **Sine fit:** Across $N = 410$ Hale-obeying balanced bipolar ARs, native `magnetic_structure.tilt_deg` yields **$\gamma = (24.7 \pm 3.3)^\circ \sin|\lambda|$** (linear slope $0.36 \pm 0.14\,^\circ/\text{deg}$; free-intercept fit $(21.9 \pm 8.7)^\circ \sin|\lambda| + (0.84 \pm 2.42)^\circ$, intercept consistent with zero). That sits right in the established observational range (~`25°–32°` $\sin|\lambda|$; [Wang & Sheeley 1989](https://doi.org/10.1007/BF00146521); [Stenflo & Kosovichev 2012](https://doi.org/10.1088/0004-637X/745/2/129); [Li & Ulrich 2012](https://doi.org/10.1088/0004-637X/758/2/115)).
- **Hemispheric symmetry & scatter:** Raw `tilt_deg` averages **`-6.3°`** in the North ($N = 228$) and **`+6.7°`** in the South ($N = 182$), giving an overall mean Joy tilt of **`+6.49° ± 0.93°`** (median `+6.65°`, $>7\sigma$ detection). Exactly **`32.0%`** of individual regions have negative (anti-Joy) tilt—reflecting the large intrinsic convective scatter (`~25–30%` anti-Joy) well documented in solar-dynamo studies.

## Umbra-to-whole-spot ratio (`umbra_fraction`) across Cycles 24 & 25

Classic white-light catalogues show that the penumbra-to-umbra area ratio $P/U$ increases with spot size (equivalently, umbra fraction $U/W = 1/(1 + P/U)$ decreases) and stays steady across solar cycles ([Hathaway 2013](https://doi.org/10.1007/s11207-013-0291-y); [Carrasco et al. 2018](https://doi.org/10.1007/s11207-018-1328-z); [Jha, Mandal & Banerjee 2019](https://doi.org/10.1007/s11207-019-1462-2)).

![SSC resolved sunspot umbra_fraction versus whole-spot area (N = 209, mu >= 0.5) showing monotonic decrease with spot size and close invariance between Solar Cycles 24 and 25.](../assets/solar-cycles-umbra.svg)

*Figure 4. Left: Resolved individual sunspot `umbra_fraction` ($U/W$) versus whole-spot `area_msh` ($\mu \ge 0.5$, $N = 209$) for Cycle 24 (navy) and Cycle 25 (orange), with binned medians and interquartile ranges. Right: Area-weighted umbra fraction $\Sigma U / \Sigma W$ across three size classes comparing Cycle 24 against Cycle 25.*

- **Cycle-to-cycle invariance and zero limb bias:** Across all three size classes, Cycle 24 and Cycle 25 are statistically indistinguishable—for large spots ($\ge 100\,\mathrm{MSH}$, $N = 22$), area-weighted $U/W$ is **`0.211`** (`P/U = 3.74`) in Cycle 24 and **`0.222`** (`P/U = 3.51`) in Cycle 25 (`0.217` combined; median `0.214`). For spots $\ge 20\,\mathrm{MSH}$ ($N = 55$), `umbra_fraction` shows no significant centre-to-limb bias (Spearman $\rho(\mu, U/W) = -0.158$, $p = 0.25$).
- **Size trend and methodological offset:** SSC strongly reproduces the expected drop in $U/W$ with spot area ($\rho = -0.716$, $p = 8.1 \times 10^{-10}$ for $\ge 20\,\mathrm{MSH}$), while larger spots are systematically darker (`intensity_contrast` vs. `area_msh`: $\rho = -0.329$, $p = 1.5 \times 10^{-11}$, median `-0.300`). For spots $\ge 100\,\mathrm{MSH}$, SSC’s `U/W = 0.217` sits directly inside the high-resolution continuum range (`U/W ≈ 0.17–0.25`; Brandt et al. 1990; Martínez Pillet et al. 1993) and slightly above historical photographic-plate catalogues (RGO/Hathaway 2013 and Kodaikanal/Jha et al. 2019: `U/W ≈ 0.14–0.17`, `P/U ≈ 5–6`). For small spots (`< 20 MSH`), SSC’s two-class per-spot K-means naturally splits pores and rudimentary-penumbra spots near their intensity midpoint (`U/W ≈ 0.46–0.49`) rather than applying a fixed photographic-plate threshold.

## What this sanity check verifies

Across **two solar cycles (2010–2025)**, native **`ssc 0.3.2.dev1`** reproduces four cornerstone empirical laws of solar activity without parameter tuning:

- **Global cycle geometry & flux:** Spörer’s butterfly drift (`-1.63 °/yr` in Cycle 24, `-1.96 °/yr` in Cycle 25), Cycle 24/25 minimum timing (`Nov 2019`), and tight sunspot-area to magnetic-flux tracking ($r = 0.85$).
- **Magnetic polarity & tilt:** Hale’s hemispheric opposition and Cycle 24 → 25 sign reversal (`96.0%` Hale / `4.0 ± 0.9%` anti-Hale on balanced magnetogram bipoles; `93.9%` from native `catalog.csv` spot fluxes), flux-dependent anti-Hale decline, and Joy’s law from native `magnetic_structure.tilt_deg` ($\gamma = (24.7 \pm 3.3)^\circ \sin|\lambda|$).
- **Internal sunspot structure:** Cycle-invariant `umbra_fraction` (`0.211` vs. `0.222` for large spots $\ge 100\,\mathrm{MSH}$) with zero limb-foreshortening drift and the expected size scaling.

**Limitations and practical guidance.** This check samples every 27 days (212 rotations) for `magnetic_structure` and every 216 days (27 snapshots) for full U-Net segmentation—not daily tracking of individual active-region lifecycles (emergence vs. decay). Because SSC depends on numbered `hmi.Mharp_720s` records, multi-year surveys should explicitly distinguish genuine solar-minimum spotless discs from occasional JSOC HARP gaps or unlinked `NOAA_AR == 0` timestamps (4 of 212 slots here). Finally, SSC’s K-means `umbra_fraction` reflects adaptive two-cluster intensity partitioning on HMI 6173 Å continuum rather than fixed photographic-plate thresholds, especially for small spots `< 20 MSH`.

[Download the 212-rotation region table (CSV)](../assets/solar-cycles-regions.csv) · [Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv)

**References.**
- G. E. Hale, F. Ellerman, S. B. Nicholson, & A. H. Joy (1919), [The Magnetic Polarity of Sun-Spots](https://doi.org/10.1086/142452), *ApJ* 49, 153.
- Y.-M. Wang & N. R. Sheeley Jr. (1989), [Average properties of bipolar magnetic regions during sunspot cycle 21](https://doi.org/10.1007/BF00146521), *Solar Physics* 124, 81–100.
- J. O. Stenflo & A. G. Kosovichev (2012), [Bipolar Magnetic Regions on the Sun: Global Analysis of the SOHO/MDI Data Set](https://doi.org/10.1088/0004-637X/745/2/129), *ApJ* 745, 129.
- J. Li & R. K. Ulrich (2012), [Long-Term Measurements of Sunspot Magnetic Tilt Angles](https://doi.org/10.1088/0004-637X/758/2/115), *ApJ* 758, 115.
- D. H. Hathaway (2013), [A Curious History of Sunspot Penumbrae](https://doi.org/10.1007/s11207-013-0291-y), *Solar Physics* 286, 347–356.
- D. H. Hathaway (2015), [The Solar Cycle](https://doi.org/10.1007/lrsp-2015-4), *Living Reviews in Solar Physics* 12, 4.
- V. M. S. Carrasco, J. M. Vaquero, R. M. Trigo, & M. C. Gallego (2018), [A Curious History of Sunspot Penumbrae: An Update](https://doi.org/10.1007/s11207-018-1328-z), *Solar Physics* 293, 104.
- B. K. Jha, S. Mandal, & D. Banerjee (2019), [Study of Sunspot Penumbra to Umbra Area Ratio Using Kodaikanal White-Light Digitised Data](https://doi.org/10.1007/s11207-019-1462-2), *Solar Physics* 294, 72.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Magnetic flux, polarity separation, and critical height](flux-scaling.md) · [Next → Sunspot scaling: Magnetic flux, darkness, morphology, and foreshortening](spot-scaling.md)
