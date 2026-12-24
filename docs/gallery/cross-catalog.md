# 7. Cross-catalogue comparison: Debrecen, NOAA/SWPC, and WDC-SILSO

**May 2010 – December 2025 (Solar Cycles 24 & 25)** · 27 full-SSC U-Net snapshots (`66` NOAA active-region groups across `466` whole spots) + 208 valid Tier-1 HARP snapshots (`1,046` region rows) compared with Debrecen HMIDD (`N = 17` co-temporal HMI pairs), Debrecen DPD (`N = 26` white-light / `N = 408` HARP pairs), NOAA/SWPC SRS (`N = 61` white-light / `N = 404` non-withheld Hale-classified `magnetic_structure` pairs), and WDC-SILSO V2.0 (`N = 193` non-withheld daily slots; `15` all-withheld slots audited separately) · `ssc 0.3.2.dev1`

Independently produced solar catalogues rarely report identical numbers for the same sunspot group. They differ in telescope optics and atmospheric seeing, continuum bandpass, outer-boundary definitions, pore-inclusion criteria, human revision practices, and active-region grouping rules ([Balmaceda et al. 2009](https://doi.org/10.1029/2009JA014299); [Győri, Ludmány & Baranyi 2017](https://doi.org/10.1093/mnras/stw2667)).

The objective of this study is to explore **methodological differences, quantitative agreement, and the consistency of scientific relationships** across independently produced catalogues. **No catalogue is designated as a reference standard for determining segmentation accuracy.** Using the unchanged 2010–2025 archive from [Case Study 5](solar-cycles.md), we compare five independent solar records symmetrically:

- **SSC (`0.3.2.dev1`, 2010–2025):** automated U-Net whole-spot segmentation and per-spot two-cluster K-means umbral separation on full-disc `4096 × 4096` SDO/HMI continuum images (`hmi.Ic_45s`) within NOAA-numbered HARPs, paired with HMI LOS magnetograms (`hmi.m_45s`).
- **SDO/HMI–Debrecen Data (HMIDD, 2010–2014):** automated segmentation (SAM) on hourly SDO/HMI continuum images with 10-minute pore persistence checks ([Baranyi, Győri & Ludmány 2016](https://arxiv.org/abs/1606.00669); [Győri, Ludmány & Baranyi 2017](https://doi.org/10.1093/mnras/stw2667))—matching SSC’s timestamps to a median **0.01 minutes** (the same HMI continuum exposure).
- **Debrecen Photoheliographic Data (DPD, 2010–2018):** daily ground-based Gyula/Debrecen white-light observations (with observatory fill-ins) processed by SAM and manually revised with SAMm to maintain continuity with the historic Royal Greenwich Observatory (RGO) series ([Baranyi, Győri & Ludmány 2016](https://arxiv.org/abs/1606.00669); [Győri, Ludmány & Baranyi 2017](https://doi.org/10.1093/mnras/stw2667)).
- **NOAA/SWPC Solar Region Summaries (SRS, 2010–2025):** daily operational active-region areas, heliographic coordinates, and Mount Wilson / Hale magnetic complexity classes ($\alpha, \beta, \beta\gamma, \delta$) compiled from the ground-based Solar Observing Optical Network (SOON) across Solar Cycles 24 and 25.
- **WDC-SILSO Daily Sunspot Number V2.0 (2010–2025):** the international daily total and hemispheric sunspot number index ([Clette & Lefèvre 2015](https://doi.org/10.24414/qnza-ac80)).

Read [3. Area, coordinates, and magnetic flux](../science/measurements.md) and the [Data dictionary](../DATA_DICTIONARY.md) for the exact SSC column definitions.

## Matching and aggregation rules

All comparisons are produced directly from the archived 2010–2025 SSC tables (`tier2_unet_spots.csv`, `tier1_27day_magnetic_structure.csv`, `tier1_27day_slots.csv`) by the standalone reproducible [analysis and figure-generation script](../assets/cross-catalog-analysis.py) without modifying SSC parameters:

- **SSC Tier-2 group aggregation:** Whole-spot rows (`feature == "whole_spot"`) are grouped by `(slot_idx, noaa)`. Group whole-spot area is the sum $\sum A_{\mathrm{ws}}$ over all spots (`split + unsplit`). Because `unsplit` spots (`umbra_fraction = NaN`, mostly tiny pores with median `0.74 MSH`, representing `2.9%` of total area overall but up to `32%` in small HMIDD groups) reflect an unresolved internal K-means split rather than zero umbra or 100% penumbra, we compute group umbral area over **resolved (`split`) spots** ($\sum_{\mathrm{split}} A_{\mathrm{ws}}\,f_u$) alongside an explicit upper sensitivity bound treating `unsplit` spots as naked pores ($\sum_{\mathrm{split}} A_{\mathrm{ws}}\,f_u + \sum_{\mathrm{unsplit}} A_{\mathrm{ws}}$), and we compute SSC penumbra-only area strictly over **resolved (`split`) spots** ($\sum_{\mathrm{split}} A_{\mathrm{ws}}(1 - f_u)$, matching SSC’s `penumbra_only` rows so `unsplit` spots are never misassigned to penumbra). Group `lat_deg`, `lcm_deg`, and fractional disc radius $r / R_\odot = r_{\mathrm{arcsec}} / (r_{\mathrm{arcsec}} + d_{\mathrm{limb}})$ are `area_msh`-weighted arithmetic means; group Carrington longitude `lon_deg` is the `area_msh`-weighted circular mean in $[0^\circ, 360^\circ)$.
- **Debrecen HMIDD & DPD matching:** Only strictly numeric NOAA group records are matched (excluding Debrecen letter-suffixed non-NOAA sub-groups). HMIDD is matched on exact UTC date and NOAA number, taking the nearest exposure within `±2.0 hr` (`median |Δt| = 0.01 min`). DPD is matched on exact UTC date and NOAA number (`median |Δt| = 2.7 hr`), with DPD `lcm_deg` adjusted for solar rotation between timestamps by $-0.55^\circ\,\mathrm{hr}^{-1}\,\Delta t$.
- **NOAA/SWPC SRS matching & Hale bucketing:** Each SRS report issued at `00:30 UT` on day $D+1$ summarizes active regions on UTC day $D$ and is matched on `(obs_date, noaa)`. Hale classes are grouped as $\alpha$ (`Alpha`), $\beta$ (`Beta`), $\beta\gamma$ (containing `Gamma` without `Delta`), and $\delta$-class (any class containing `Delta`). Tier-1 magnetic-structure comparisons restrict to $|\mathrm{longitude\_deg}| \le 60^\circ$, with an explicit $|\mathrm{longitude\_deg}| \le 45^\circ$ withholding sensitivity check.
- **WDC-SILSO V2.0 matching & missing-data treatment:** Matched by UTC date across all `208` valid Tier-1 slots (`status` in `ok`, `spotless_disc`) and `26` Tier-2 U-Net snapshots (`slot_idx % 8 == 0`). Slots where every numbered HARP on disc triggered `model_withheld` (`N = 15`) are audited and omitted from headline correlation coefficients rather than treated as zero flux.

## Heliographic and disc-position agreement across catalogues

Comparing area-weighted SSC Tier-2 group centroids against HMIDD, DPD, and NOAA SRS tests whether SSC’s heliographic and helioprojective coordinate frames align consistently across independently processed catalogues.

![Coordinate comparison between SSC and Debrecen HMIDD, Debrecen DPD, and NOAA/SWPC SRS for Carrington longitude, heliographic latitude, and radial disc position.](../assets/cross-catalog-coordinates.svg)

*Figure 1. Group-by-group coordinate comparison between SSC Tier-2 area-weighted centroids and independently produced catalogues. (a) Carrington longitude `lon_deg` versus Debrecen HMIDD (`N = 17`, `0.01 min` median $|\Delta t|$) and DPD (`N = 26`). (b) Heliographic latitude `lat_deg` versus HMIDD, DPD, and NOAA SRS (`N = 61`). (c) Radial disc position $r_{\mathrm{arcsec}} / (r_{\mathrm{arcsec}} + d_{\mathrm{limb}})$ versus Debrecen $r/R_\odot$.*

| Coordinate | Comparison catalogue | Matched $N$ | Median $\lvert\Delta t\rvert$ | Median offset (SSC − Comp.) | MAD | RMSD | Pearson $r$ |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| `lon_deg` (Carrington) | Debrecen HMIDD (2010–2014) | `17 / 18` | `0.01 min` | `+0.17°` | `0.32°` | `1.62°` | — |
| `lon_deg` (Carrington) | Debrecen DPD (2010–2018) | `26 / 27` | `2.7 hr` | `+0.29°` | `0.45°` | `1.28°` | — |
| `lon_deg` (Carrington) | NOAA/SWPC SRS (2010–2025) | `61 / 66` | daily (00:30 UT) | `-0.28°` | `1.36°` | `2.72°` | — |
| `lat_deg` | Debrecen HMIDD | `17 / 18` | `0.01 min` | `-0.11°` | `0.18°` | `0.95°` | `0.9986` |
| `lat_deg` | Debrecen DPD | `26 / 27` | `2.7 hr` | `-0.01°` | `0.19°` | `0.78°` | `0.9989` |
| `lat_deg` | NOAA/SWPC SRS | `61 / 66` | daily | `+0.03°` | `0.40°` | `1.94°` | `0.9929` |
| `lcm_deg` | Debrecen HMIDD | `17 / 18` | `0.01 min` | `+0.27°` | `0.37°` | `1.64°` | `0.9994` |
| `lcm_deg` (rot.-adj.) | Debrecen DPD | `26 / 27` | `2.7 hr` | `+0.28°` | `0.40°` | `1.28°` | `0.9996` |
| $r/R_\odot$ (`r_arcsec`, `limb_distance_arcsec`) | Debrecen HMIDD | `17 / 18` | `0.01 min` | `-0.0013` | `0.0040` | `0.0228` | `0.9954` |
| $r/R_\odot$ (`r_arcsec`, `limb_distance_arcsec`) | Debrecen DPD | `26 / 27` | `2.7 hr` | `-0.0082` | `0.0193` | `0.0460` | `0.9842` |
| `magnetic_structure.latitude_deg` | Debrecen DPD (Tier 1) | `408` | daily | `+0.01°` | `0.94°` | `2.14°` | `0.9904` |

- **Consistent coordinate frames (`lon_deg`, `lat_deg`, `lcm_deg`):** On co-temporal HMI exposures (`median |Δt| = 0.01 min`), SSC’s Carrington longitude (`lon_deg`, incorporating SDO’s `HGLN_OBS` parallax offset) and latitude (`lat_deg`) agree with Debrecen HMIDD within median offsets of **`+0.17°`** and **`-0.11°`** (MAD `0.32°` and `0.18°`), with comparable alignment against daily DPD (`-0.01°` latitude, `+0.29°` longitude).
- **Radial disc position (`r_arcsec`, `limb_distance_arcsec`):** Combining SSC’s helioprojective disc radius and limb distance as $r_{\mathrm{arcsec}} / (r_{\mathrm{arcsec}} + d_{\mathrm{limb}})$ agrees with Debrecen HMIDD’s $r/R_\odot$ across `0.25–0.95 R_⊙` to a median difference of **`-0.0013`** (`r = 0.9954`).
- **Grouping-boundary centroid shifts:** Three HMIDD pairs differ by `3°–4°` in `lon_deg`—NOAA `11902` (`+3.45°`, a small 2-pore group), NOAA `12087` (`-3.63°`, near-limb `lcm = 66°`, `1.49 hr` apart), and NOAA `12094` (`+4.24°`, a dispersed 17-spot group where SSC’s HARP footprint includes trailing pores partitioned differently by HMIDD). These outliers arise from group-membership boundaries rather than coordinate-frame offsets.

## Whole-spot versus umbral areas: why the two behave so differently

The most informative methodological difference appears when **whole-spot area**, **umbral area**, and **penumbra-only area** are compared symmetrically across all four area catalogues.

| Feature & comparison pair | Matched $N$ | Pearson $r$ | Spearman $\rho$ | Median ratio | IQR of ratio |
| --- | ---: | ---: | ---: | ---: | --- |
| **Whole-spot area:** SSC / NOAA SRS | `61` | `0.934` | `0.934` | **`0.951×`** | `[0.509, 1.302]` |
| **Whole-spot area:** SSC / Debrecen HMIDD | `17` | `0.980` | `0.917` | **`0.654×`** | `[0.380, 0.744]` |
| **Whole-spot area:** SSC / Debrecen DPD | `26` | `0.983` | `0.968` | **`0.617×`** | `[0.396, 0.734]` |
| *Whole-spot area (external pair):* DPD / HMIDD | `17` | `0.995` | — | **`1.017×`** | `[0.934, 1.103]` |
| *Whole-spot area (external pair):* DPD / NOAA SRS | `26` | `0.987` | — | **`1.477×`** | `[1.184, 1.650]` |
| **Umbral area (resolved):** SSC / Debrecen DPD | `24` | **`0.986`** | `0.950` | **`1.069×`** | `[0.888, 1.374]` |
| **Umbral area (resolved):** SSC / Debrecen HMIDD | `17` | `0.959` | `0.760` | **`0.831×`** | `[0.558, 1.024]` |
| *Umbral area (external pair):* DPD / HMIDD | `17` | `0.962` | — | **`0.743×`** | `[0.503, 0.882]` |
| **Penumbra-only (split spots):** SSC / HMIDD | `17` | `0.975` | — | **`0.563×`** | `[0.306, 0.686]` |
| **Penumbra-only (split spots):** SSC / DPD | `25` | `0.976` | — | **`0.471×`** | `[0.250, 0.647]` |

![Whole-spot group area, umbral group area, and size-binned umbra versus whole-spot area ratios across SSC, NOAA/SWPC SRS, Debrecen DPD, and Debrecen HMIDD.](../assets/cross-catalog-areas.svg)

*Figure 2. Symmetric comparison of active-region areas across catalogues without treating any dataset as ground truth. (a) Whole-spot group area for SSC versus NOAA/SWPC SRS (`N = 61`), DPD (`N = 26`), and HMIDD (`N = 17`), showing `1:1` (dashed grey) and `0.65×` (dotted blue) guides; the vertical green stack at `10 MSH` reflects NOAA SRS’s `10 MSH` reporting floor for small groups. (b) Umbral group area for SSC K-means versus DPD (`N = 24`) and HMIDD (`N = 17`). (c) Median SSC-to-catalogue ratios (with IQR error bars) across three group-size bins (`< 50`, `50–150`, and `≥ 150 MSH`), separating umbral area (solid lines, filled symbols) from whole-spot area (dotted/dashed lines).*

Decomposing the matched active regions by **sub-structure (umbra vs. penumbra)** and **group size** reveals three consistent patterns:

1. **Umbral cores converge on mature groups (`≥ 150 MSH`), while DPD and HMIDD themselves diverge on smaller umbrae:**
   - For mature active regions (`≥ 150 MSH`), SSC’s per-spot K-means umbral area agrees with **both** Debrecen catalogues within ~1%: **`SSC / HMIDD = 1.006×`** (`N = 7`, IQR `[0.790, 1.032]`) and **`SSC / DPD = 1.014×`** (`N = 11`, IQR `[0.949, 1.161]`)—illustrated by large groups such as NOAA `11131` (`86.0` SSC vs. `84.6` HMIDD vs. `75.0` DPD MSH) and NOAA `11899` (`150.6` vs. `143.9` vs. `146.0` MSH).
   - Across all `N = 17` common active regions, **DPD and HMIDD themselves differ in umbral area (`DPD / HMIDD = 0.743×`)** even while agreeing within `2%` in whole-spot area (`1.017×`), consistent with [Győri, Ludmány & Baranyi (2017)](https://doi.org/10.1093/mnras/stw2667)’s observation that ground-based seeing and automated versus human-revised thresholding affect small umbral detections differently in DPD and HMIDD. SSC’s resolved umbral ratio sits *between* the two Debrecen datasets (`0.831×` HMIDD, `1.069×` DPD; under the upper sensitivity bound treating `unsplit` spots as 100% umbral pores, the medians rise to `0.958×` HMIDD and `1.183×` DPD).
   - Physically, the **umbra–penumbra transition** is a steep, high-contrast intensity jump, so independent segmentation pipelines tend to place mature umbral boundaries at very similar radii once spots are well resolved.

2. **Outer penumbral boundaries and small-group pore rules drive almost the entire whole-spot divergence:**
   - Computing SSC penumbra-only area strictly over **split spots** ($\sum_{\mathrm{split}} A_{\mathrm{ws}}(1 - f_u)$, excluding `unsplit` pores) shows that nearly all of the whole-spot offset between SSC and Debrecen lives in the penumbra: **`SSC / HMIDD = 0.563×`** (`0.686×` on mature groups `≥ 150 MSH`) and **`SSC / DPD = 0.471×`** (`N = 25` groups with non-zero split penumbra; `0.643×` on `≥ 150 MSH`). (If `unsplit` spots were naively added to penumbra, the medians shift only slightly to `0.571×` and `0.482×`, and are unchanged at `0.686×` on mature HMIDD groups.)
   - Unlike the steep umbral core, the **penumbra–quiet-Sun edge** is a gradual, filamentary intensity transition (`~0.85–0.95 I_qs`), so different segmentation methodologies—SSC’s U-Net probability contour, NOAA/SOON operational outlines, and Debrecen’s SAM/SAMm thresholds tied to the historic RGO scale—systematically place the outer perimeter at different brightness levels. On this matched sample, **`DPD / NOAA = 1.477×`** directly matches the `~1.49×` ratio between photographic-scale and operational areas reported by [Balmaceda et al. (2009)](https://doi.org/10.1029/2009JA014299) and [Hathaway (2015)](https://doi.org/10.1007/lrsp-2015-4), with SSC’s U-Net contours sitting near the NOAA/SRS scale (`0.951×` overall; `1.04–1.09×` for groups `≥ 50 MSH`).
   - **Small-group dependence (`< 50 MSH`):** For the smallest matched groups (`< 50 MSH`), SSC’s whole-spot ratio drops to **`0.36–0.40×`** against *all three* catalogues (`0.361×` NOAA, `0.380×` HMIDD, `0.401×` DPD), reflecting both SSC’s conservative segmentation of small pores and NOAA SRS’s `10 MSH` reporting floor.

3. **Matched-sample umbra-to-whole-spot area fraction ($A_u / A_{\mathrm{ws}}$):**
   - Evaluated on the **exact same `N = 17` common active regions** (`N = 7` mature groups `≥ 150 MSH`), the three catalogues form a clear methodological staircase in group-level $A_u / A_{\mathrm{ws}}$:
     - **Debrecen DPD:** median **`0.142`** (IQR `[0.081, 0.174]`; **`0.142`** for `≥ 150 MSH`)
     - **Debrecen HMIDD:** median **`0.206`** (IQR `[0.176, 0.297]`; **`0.176`** for `≥ 150 MSH`)
     - **SSC:** median **`0.277`** (IQR `[0.238, 0.378]`; **`0.238`** for `≥ 150 MSH`, using resolved umbra over total group area; restricting to split-spot denominator gives **`0.361`** / `0.241`, and treating `unsplit` pores as 100% umbra gives **`0.395`** / `0.241`—all cleanly above HMIDD and DPD)
   - This directly explains why SSC’s `umbra_fraction` in [Case Study 5](solar-cycles.md) (`0.217` on large individual spots) sits above historic DPD/RGO values (`0.16–0.17`): the difference reflects how each methodology defines the outer penumbral boundary relative to a broadly consistent umbral core. Meanwhile, **linear correlations and physical scaling laws remain closely aligned across all catalogues** (`r = 0.934–0.995` for whole-spot and umbral areas, and `log–log r = 0.810`, `ρ = 0.824` between SSC Tier-1 `active_unsigned_flux_mx` and DPD whole-spot area across `N = 275` disc-interior HARPs).

## Consistency between SSC PIL diagnostics and NOAA Hale magnetic classes

In [Schrijver (2007)](https://doi.org/10.1086/511857), the magnetic flux concentrated near strong-gradient polarity inversion lines ($R$) separated simple unipolar/bipolar active regions from magnetically complex, flare-productive $\beta\gamma$ and $\delta$ regions by roughly an order of magnitude. We test whether three automated SSC `magnetic_structure` diagnostics reproduce the same physical ordering across independent daily NOAA/SWPC Hale classifications:

1. `strong_pil_length_mm` — length of photospheric polarity inversion lines with horizontal gradient $|\nabla_h B_z| \ge 50\,\mathrm{G/Mm}$.
2. `near_strong_pil_flux_mx` — unsigned magnetic flux within `15 Mm` of the strong-gradient PIL (SSC’s operational analogue of Schrijver’s $R$).
3. `mean_gradient_g_mm` — mean horizontal gradient $|\nabla_h B_z|$ across the HARP region of interest.

Matching SSC’s Tier-1 archive (`|longitude_deg| <= 60°`, 2010–2025) against daily NOAA/SWPC SRS classifications yields `480` region pairs: **`404` non-withheld models** (`110` $\alpha$, `225` $\beta$, `47` $\beta\gamma$, `22` $\delta$-class) and `76` regions where SSC’s `incomplete_boundary|model_withheld` safeguard withheld the planar model (audited below).

![SSC strong-gradient PIL length, near-strong-PIL magnetic flux, and mean horizontal gradient grouped by independent NOAA/SWPC Hale magnetic complexity class across N = 404 active regions.](../assets/cross-catalog-hale-pil.svg)

*Figure 3. Distributions of SSC `magnetic_structure` diagnostics grouped by NOAA/SWPC Hale magnetic complexity class ($\alpha$, $\beta$, $\beta\gamma$, and $\delta$-class; $N = 404$ non-withheld disc-interior HARPs, 2010–2025). Boxes show medians and interquartile ranges; zero values in log panels (a)–(b) are displayed at the lower floor (`0.5 Mm` and `5 × 10¹⁹ Mx`).*

| SSC `magnetic_structure` parameter | $\alpha$ ($N = 110$) | $\beta$ ($N = 225$) | $\beta\gamma$ ($N = 47$) | $\delta$-class ($N = 22$) | $\delta / \alpha$ median ratio | Kruskal–Wallis $H$ ($p$) |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `strong_pil_length_mm` [Mm] | `32.8` `[15.0, 65.0]` | `56.2` `[23.7, 121.5]` | `223.7` `[140.0, 331.5]` | **`362.0`** `[210.2, 609.4]` | **`11.0×`** | `137.2` ($1.5 \times 10^{-29}$) |
| `near_strong_pil_flux_mx` [$10^{21}$ Mx] | `3.14` `[1.74, 5.82]` | `4.20` `[2.12, 9.11]` | `17.62` `[10.28, 23.10]` | **`25.65`** `[17.28, 46.57]` | **`8.2×`** | `131.8` ($2.2 \times 10^{-28}$) |
| `mean_gradient_g_mm` [G/Mm] | `39.8` `[36.9, 42.9]` | `43.1` `[38.7, 47.6]` | `48.9` `[45.9, 52.1]` | **`49.6`** `[47.1, 55.8]` | **`1.25×`** | `85.8` ($1.8 \times 10^{-18}$) |
| `active_unsigned_flux_mx` [$10^{21}$ Mx] | `3.77` `[2.18, 7.59]` | `5.99` `[2.62, 11.10]` | `18.19` `[12.29, 31.42]` | **`31.37`** `[18.93, 53.69]` | **`8.3×`** | `116.6` ($4.1 \times 10^{-25}$) |

All four diagnostics increase **strictly monotonically** across $\alpha \rightarrow \beta \rightarrow \beta\gamma \rightarrow \delta$ (pairwise $\alpha$ vs. $\delta$ Mann–Whitney $p \le 4.3 \times 10^{-10}$ in every case). Both `strong_pil_length_mm` (`11.0×` jump, $H = 137.2$) and `near_strong_pil_flux_mx` (`8.2×` jump, $H = 131.8$) separate complex magnetic topologies even more sharply than total `active_unsigned_flux_mx` ($H = 116.6$), whereas `mean_gradient_g_mm` spans a narrower dynamic range (`39.8 → 49.6 G/Mm`, `1.25×`) because it averages $|\nabla_h B_z|$ across the full rectangular HARP ROI (including quiet-Sun margin) rather than restricting to the PIL.

## Solar-cycle consistency with WDC-SILSO V2.0 and missing-magnetic-data audit

Comparing SSC’s disc-integrated activity indicators against **WDC-SILSO daily Sunspot Number V2.0** (`SN_tot`, `SN_north`, `SN_south`) over May 2010 – December 2025 requires first auditing why certain Tier-1 magnetic-structure entries are missing (`NaN`).

**Missing magnetic data audit (`1,046` HARPs across `208` valid Tier-1 slots):**
- **HARP level:** Of `1,046` numbered HARP rows across the `188` active slots, **`666` (`63.7%`)** have complete `magnetic_structure` rows and **`380` (`36.3%`)** triggered SSC’s `model_withheld` safeguard: **`286` (`75.3%`)** lie near the solar limb ($|\mathrm{lon}| > 60^\circ$), **`93` (`24.5%`)** sit within $|\mathrm{lon}| \le 60^\circ$ with wide ROIs or `50 Mm` context margins touching the limb (`incomplete_boundary`), and **`1`** had an off-disc HARP centre.
- **Slot level (`208` valid slots = `20` confirmed spotless discs + `188` active slots):** Across the `188` active slots, `32` have zero withheld HARPs, `141` have partial withholding (typically near-limb regions omitted while disc-interior regions succeed), and **`15` slots have every numbered HARP on disc withheld** (`n_valid == 0`)—comprising `13` low-activity/limb-only dates (`SN = 0–38`) plus two active dates: `2014-08-14` (`SN = 86`, single HARP at `+71.1°`) and `2024-10-26` (`SN = 217`, two limb HARPs at `|lon| > 73°` plus an 11-NOAA southern super-HARP `HARP 12094` whose footprint clipped the limb). Six additional low-activity slots (`2011-01-26`, `2016-12-25`, `2018-01-07`, `2018-09-07`, `2019-01-20`, `2021-04-09`) are **not** withheld: they contain valid `magnetic_structure` rows with genuine `0.0` active flux because no smoothed pixels reached the `100 G` active-region threshold (`SN = 0` on 4 of the 6 dates).
- **Hale-class withholding check (`|lon| <= 60°` vs. `|lon| <= 45°`):** Within $|\mathrm{lon}| \le 60^\circ$, withholding rates are comparable across all four Hale classes—`Alpha` `17.3%` (`23/133`), `Beta` `13.1%` (`34/259`), `Beta-Gamma` `24.2%` (`15/62`), `Delta` `15.4%` (`4/26`)—concentrated near `|lon| ≈ 48°–55°`. Restricting strictly to $|\mathrm{lon}| \le 45^\circ$ drops total withholding to **`4.6%` (`16/350`: `2.2%` $\alpha$, `5.2%` $\beta$, `6.5%` $\beta\gamma$, `4.5%` $\delta$)** and preserves the exact same monotonic ordering (`strong_pil_length_mm`: `27.0 → 46.9 → 223.7 → 331.8 Mm`, `12.3×`; `near_strong_pil_flux_mx`: `2.84 → 3.84 → 17.62 → 23.73 × 10²¹ Mx`, `8.4×`; `mean_gradient_g_mm`: `39.5 → 42.7 → 48.8 → 49.4 G/Mm`, `1.25×`), confirming that Hale-class separation is not a withholding selection effect.

![15.7-year tracking of SSC 13-Carrington-rotation active unsigned flux against WDC-SILSO daily sunspot number V2.0 and direct daily comparison with the 15 all-withheld slots explicitly marked.](../assets/cross-catalog-silso.svg)

*Figure 4. (a) 13-rotation rolling means of SSC Tier-1 disc-integrated `active_unsigned_flux_mx` (solid blue, with the `15` all-withheld slots treated as `NaN`) and WDC-SILSO daily total sunspot number $S_N$ V2.0 (dashed orange) from May 2010 through December 2025, with daily $S_N$ on the `26` U-Net dates (grey circles). (b) Direct unsmoothed daily comparison of SSC Tier-1 active flux (`N = 193` non-withheld slots, blue circles; `N = 15` all-withheld slots explicitly shown as red crosses along zero and omitted from $r$) and Tier-2 U-Net full-disc sunspot area (`N = 26`, orange triangles) against WDC-SILSO daily $S_N$.*

- **Full-disc U-Net sunspot area (`N = 26` snapshots):** correlates tightly with daily WDC-SILSO $S_N$ (**Pearson `r = 0.898`**, $p = 4.8 \times 10^{-10}$; **Spearman `ρ = 0.920`**) and is unaffected by planar extrapolation boundaries.
- **Disc-integrated active magnetic flux (`N = 193` non-withheld slots):** Treating the `15` all-withheld dates as missing (`NaN`) rather than `0.0` (while retaining all `20` spotless discs and `6` non-withheld sub-100 G slots as genuine zeros) gives **Pearson `r = 0.838`** ($p = 2.4 \times 10^{-52}$), **Spearman `ρ = 0.886`**, and hemispheric correlations of **North `r = 0.776`** and **South `r = 0.822`**. (Including the `15` all-withheld dates as zero depresses the correlation to `r = 0.815`, `ρ = 0.860`, North `0.773`, South `0.788`—most noticeably in the South because `HARP 12094` on `2024-10-26` was southern.)

## What this cross-catalogue comparison establishes—and its limits

Comparing the unchanged 2010–2025 `ssc 0.3.2.dev1` archive symmetrically across four independently produced solar catalogues demonstrates where automated measurements converge and where methodological definitions control absolute scales:

- **Coordinate consistency (`lon_deg`, `lat_deg`, `lcm_deg`, `r_arcsec`, `limb_distance_arcsec`):** Sub-degree agreement with HMIDD on co-temporal HMI exposures (`+0.17°` median Carrington longitude, `-0.11°` latitude) and `0.0013 R_⊙` agreement (`r = 0.9954`) in fractional radial disc position, subject to `3°–4°` centroid shifts on a handful of dispersed groups where HARP and Debrecen group-membership boundaries differ.
- **Whole-spot versus umbral boundary sensitivity:** Linear correlations across SSC, NOAA SRS, DPD, and HMIDD are uniformly high (`r = 0.934–0.995`), and **umbral areas converge tightly on mature active regions (`1.01×` against both HMIDD and DPD for `≥ 150 MSH`)**, while **outer penumbral boundary definitions and small-pore criteria** produce systematic differences in whole-spot areas and group-level $A_u / A_{\mathrm{ws}}$ (`DPD 0.142 → HMIDD 0.206 → SSC 0.277` on the exact same `17` regions). These differences reflect boundary conventions across catalogues rather than an established segmentation defect in any single dataset.
- **Consistency of physical relationships (`strong_pil_length_mm`, `near_strong_pil_flux_mx`, `mean_gradient_g_mm`):** Automated SSC PIL and gradient metrics separate independent NOAA/SWPC Hale complexity classes strictly monotonically ($p \le 1.8 \times 10^{-18}$, robust to `|lon| <= 45°` withholding sensitivity), and disc-integrated SSC activity tracks WDC-SILSO V2.0 consistently across Cycles 24 and 25.

**Scope limits and practical guidance:**
1. Matched Tier-2 samples for HMIDD (`N = 17`, 2010–2014) and DPD (`N = 26`, 2010–2018) are modest in size because they inherit the pre-registered 216-day cadence of [Case Study 5](solar-cycles.md); they quantify methodological behaviour cleanly but are not a dense cross-calibration over every solar-cycle phase.
2. When building disc-integrated time series from `magnetic_structure.active_unsigned_flux_mx`, inspect `quality_flags` so `model_withheld` dates (especially limb-touching super-HARPs) are recorded as `NaN` rather than zero, and note that `141 / 188` active slots omit one or more near-limb HARPs via partial withholding.
3. Because `mean_gradient_g_mm` averages $|\nabla_h B_z|$ over the full rectangular HARP ROI rather than the PIL alone, its Hale-class contrast (`1.25×`) is substantially smaller than `strong_pil_length_mm` (`11.0×`) or `near_strong_pil_flux_mx` (`8.2×`).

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
