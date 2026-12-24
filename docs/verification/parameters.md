# 4. Parameter validation

This page tracks SSC’s **91 checkable scientific parameters and external identifiers**—**55** from the spot and umbra catalogue and **36** across the optional potential-field model tables—against published scientific studies, equivalent checks, and automated numerical tests.

Internal schema definitions, pipeline configuration labels, and data-completeness bookkeeping fields are excluded from the validation tables below (they are still covered by automated schema and unit tests in [1. Verification results](../VERIFICATION.md)):

- **Catalogue schema, flags, and completeness (`14` of `69` columns in `ssc.output_columns("all")`):** `spot_key`, `feature_id`, `obs_type`, `quantity`, `unit`, `feature`, `spot_id`, `parent_spot_id`, `area_method`, `touches_boundary`, `quality_flags`, `n_valid`, `valid_fraction`, `flux_valid_fraction`.
- **Optional model configuration and completeness (`4` fields):** `magnetic_structure.step_mm`, `magnetic_structure.valid_fraction`, `magnetic_structure.context_fraction`, and `decay_index.height_mm` (alongside the table keys, `device`, and `quality_flags` already omitted from the model summaries).

The long-term goal is to evaluate every scientific parameter and external identifier against independent published studies so users can see exactly what has been reproduced, on what sample, and what remains open.

## Evidence levels

| Status | Meaning |
| --- | --- |
| **Literature sanity check** | Evaluated against a published result or independently produced catalogue in an SSC case study. Evidence may be a direct measurement comparison, a population-level relationship, or a qualitative reproduction; it does not establish accuracy of individual measurements. Discrepancies and scope are described in the linked study. |
| **Equivalent check** | Exact unit conversion, mathematically identical expression, or numerically equivalent secondary estimator (verified by automated tests) of a parameter already evaluated in a **Literature sanity check**—no separate case study is needed. |
| **Numerical / unit check** | Verified on controlled synthetic inputs, analytical solutions, or one archived HMI exposure in [1. Verification results](../VERIFICATION.md), with no published-study reproduction yet. |
| **Not yet tested** | Implemented and schema-checked (or awaiting a published-paper comparison). |

## Summary of current coverage

| Table / group | Tracked parameters | Literature sanity check | Equivalent check | Numerical / unit check only | Not yet tested |
| --- | ---: | ---: | ---: | ---: | ---: |
| Spot & umbra catalogue (`catalog.*`) | **55** | 29 | 10 | 7 | 9 |
| `magnetic_structure` (potential-field model) | **14** | 8 | 4 | 2 | 0 |
| `potential_field` (elevated profiles) | **17** | 0 | 0 | 7 | 10 |
| `decay_index` (PIL height profiles) | **5** | 3 | 2 | 0 | 0 |
| **Total tracked parameters** | **91** | **40** | **16** | **16** | **19** |

*Note: [Case Study 4](../gallery/noaa-13354.md) (Abramenko & Suleymanova 2026) reproduced NOAA 13354’s unsigned magnetic flux (> 18 G) and spatial autocorrelation using SSC-prepared magnetograms with separate analysis code; spot-level `signed_flux_mx` was tested in [Case Study 1](../gallery/solar-cycles.md) via Hale’s polarity law, and spot-level `unsigned_flux_mx`, `positive_flux_mx`, `negative_flux_mx`, and `flux_imbalance` in [Case Study 5](../gallery/spot-scaling.md).*

---

## Spot and umbra catalogue (55 tracked parameters)

### External identifiers and mask size (4)

| Parameter | Status | Case study / reference | Notes |
| --- | --- | --- | --- |
| `time` | Literature sanity check | [Case Study 4](../gallery/noaa-13354.md), [3](../gallery/noaa-13354-growth.md), [10](../gallery/flux-scaling.md), [1](../gallery/solar-cycles.md), [2](../gallery/cross-catalog.md) | Exposure UTC timestamp (`DATE-OBS`) matched within `0.01 min` against Debrecen HMIDD ($N = 17$) and aligned across Debrecen DPD, NOAA SRS, WDC-SILSO, and HMI SHARP. |
| `noaa` | Literature sanity check | [Case Study 4](../gallery/noaa-13354.md), [3](../gallery/noaa-13354-growth.md), [9](../gallery/modelling.md), [1](../gallery/solar-cycles.md), [2](../gallery/cross-catalog.md) | NOAA active-region assignment from HARP metadata cross-checked against independent NOAA/SWPC SRS (`61` regions), Debrecen DPD (`26` / `408` regions), and HMIDD (`17` regions), confirming co-located latitudes (`-0.01°` to `-0.11°` median, $r = 0.993\text{–}0.9994$). |
| `harpnum` | Literature sanity check | [Case Study 4](../gallery/noaa-13354.md), [3](../gallery/noaa-13354-growth.md), [9](../gallery/modelling.md), [10](../gallery/flux-scaling.md), [1](../gallery/solar-cycles.md), [2](../gallery/cross-catalog.md) | JSOC HMI Active Region Patch identifier cross-checked directly against `hmi.sharp_720s` vector SHARP records (`USFLUX`, $r = 0.98$, $N = 28$ in Case Study 10) and HARP-to-NOAA mapping in Case Studies 1 and 2. |
| `n_pixels` | Numerical / unit check | [Verification](../VERIFICATION.md), [Case Study 6](../gallery/spot-geometry.md) | Mask pixel count checked in controlled-input tests and used in ensemble perimeter–area scaling ($N = 162$ spots $\ge 50$ px). |

### Position and viewing geometry (11)

| Parameter | Status | Case study / reference | Notes |
| --- | --- | --- | --- |
| `lat_deg` | Literature sanity check | [Case Study 3](../gallery/noaa-13354-growth.md), [1](../gallery/solar-cycles.md), [2](../gallery/cross-catalog.md) | Reproduced Spörer’s butterfly drift across Cycles 24 (`-1.53 ± 0.23 °/yr`) and 25 (`-2.32 ± 0.39 °/yr`, $N = 466$; Hathaway 2015) and agrees with Debrecen HMIDD (`-0.11°`, MAD `0.18°`, $N = 17$), DPD (`-0.01°`, $N = 26$), and NOAA SRS ($r = 0.993$, $N = 61$). |
| `lon_deg` | Literature sanity check | [Verification](../VERIFICATION.md), [Case Study 2](../gallery/cross-catalog.md) | Observer-corrected Carrington longitude agrees with SunPy (`-0.0034°` SDO parallax) and independently with Debrecen HMIDD at `0.01 min` cadence (`+0.17°` median, `0.32°` MAD, $N = 17$), DPD (`+0.29°`, `0.45°` MAD, $N = 26$), and NOAA SRS (`-0.28°`, `1.36°` MAD, $N = 61$); modest matched sample, with `3°–4°` grouping-boundary shifts on 3 dispersed HMIDD groups. |
| `lcm_deg` | Literature sanity check | [Case Study 1](../gallery/solar-cycles.md), [6](../gallery/spot-geometry.md), [2](../gallery/cross-catalog.md) | Stonyhurst central-meridian distance reproduced spot-level Hale’s law (`31/33 = 93.9%`), no detected area–longitude trend ($p = 0.46$), E–W symmetry ($p = 0.34$), and co-temporal HMIDD agreement (`+0.27°` median, $r = 0.9994$, $N = 17$). |
| `x_arcsec` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 2](../gallery/cross-catalog.md) | Helioprojective West coordinate of the exact same `SkyCoord` centroid checked via `lat_deg`, `lcm_deg`, and `r_arcsec`; verified on archived HMI data. |
| `y_arcsec` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 2](../gallery/cross-catalog.md) | Helioprojective North coordinate of the exact same `SkyCoord` centroid checked via `lat_deg`, `lcm_deg`, and `r_arcsec`; verified on archived HMI data. |
| `r_arcsec` | Literature sanity check | [Verification](../VERIFICATION.md), [Case Study 2](../gallery/cross-catalog.md) | Combined with `limb_distance_arcsec` as $r_{\mathrm{arcsec}} / (r_{\mathrm{arcsec}} + d_{\mathrm{limb}})$, agrees with Debrecen HMIDD $r/R_\odot$ (`-0.0013` median, `RMSD 0.023`, $r = 0.9954$, $N = 17$) and DPD (`-0.0082`, $r = 0.9842$, $N = 26$) across `0.25–0.95 R_⊙` (modest matched sample). |
| `theta_deg` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 2](../gallery/cross-catalog.md) | Exact image-plane azimuthal position angle $\operatorname{atan2}(y_{\mathrm{arcsec}}, x_{\mathrm{arcsec}})$ of the checked `(lat_deg, lcm_deg)` / `(x_arcsec, y_arcsec)` centroid (distinct from heliocentric angle $\arccos\mu$). |
| `mu` | Literature sanity check | [Case Study 1](../gallery/solar-cycles.md), [6](../gallery/spot-geometry.md) | Foreshortening cosine $\cos\theta$ showed no statistically significant trend in `umbra_fraction` ($p = 0.25$, $N = 55$) or de-projected `area_msh` above `5 MSH` ($p = 0.67$, $N = 120$), while observing the expected trend in projected `eccentricity` $\sqrt{1 - \mu^2}$ ($\rho = -0.500$, $p = 9.1 \times 10^{-6}$). |
| `limb_distance_arcsec` | Literature sanity check | [Case Study 2](../gallery/cross-catalog.md) | Cross-checked via $r_{\mathrm{arcsec}} / (r_{\mathrm{arcsec}} + d_{\mathrm{limb}})$ agreement with Debrecen HMIDD (`-0.0013` median, $r = 0.9954$, $N = 17$) and DPD ($r = 0.9842$, $N = 26$) up to $r/R_\odot \approx 0.95$; tests geometric consistency across catalogues rather than a single ground-truth limb definition. |
| `x_px` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 2](../gallery/cross-catalog.md) | Full-disc pixel x-centroid mapped directly through `pixel_to_world` into the checked `(lat_deg, lcm_deg, r_arcsec)` coordinates; verified in alignment tests. |
| `y_px` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 2](../gallery/cross-catalog.md) | Full-disc pixel y-centroid mapped directly through `pixel_to_world` into the checked `(lat_deg, lcm_deg, r_arcsec)` coordinates; verified in alignment tests. |

### Area and morphology (17)

| Parameter | Status | Case study / reference | Notes |
| --- | --- | --- | --- |
| `area_msh` | Literature sanity check | [Case Study 3](../gallery/noaa-13354-growth.md), [1](../gallery/solar-cycles.md), [5](../gallery/spot-scaling.md), [6](../gallery/spot-geometry.md), [2](../gallery/cross-catalog.md) | Fitted Muraközy et al. (2014)’s growth profile, flux tracking ($r = 0.85$), Mandal et al. (2021) group dominance ($R = 0.589$), no detected area–viewing cosine trend ($p = 0.67$), WDC-SILSO $S_N$ tracking ($r = 0.898$, $N = 26$), and linear cross-catalogue correlation ($r = 0.934–0.983$; absolute scale catalogue-dependent: `0.95×` NOAA, `0.65×` HMIDD, `0.62×` DPD). |
| `area_deg2` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 3](../gallery/noaa-13354-growth.md), [1](../gallery/solar-cycles.md), [5](../gallery/spot-scaling.md), [6](../gallery/spot-geometry.md), [2](../gallery/cross-catalog.md) | Exact constant-factor unit conversion of `area_msh`; verified on controlled inputs. |
| `area_km2` | Literature sanity check | [Case Study 5](../gallery/spot-scaling.md) | Reproduced spot magnetic flux–area scaling ($\langle\lvert B_z\rvert\rangle = \Phi/A = 980\,\mathrm{G}$ median, $711\,\mathrm{G}$ mature disc-centre) against Tlatov & Pevtsov (2014) and Muñoz-Jaramillo et al. (2015). |
| `spherical_area_msh` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 1](../gallery/solar-cycles.md) | Secondary spherical-corner area estimator agreeing with Jacobian `area_msh` within `4.1 × 10⁻⁵` across 466 spots (Case Study 1) and `0.014%` across 10 HARPs. |
| `spherical_area_deg2` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 1](../gallery/solar-cycles.md) | Exact constant-factor unit conversion of `spherical_area_msh` / `area_msh`. |
| `spherical_area_km2` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 1](../gallery/solar-cycles.md), [5](../gallery/spot-scaling.md) | Exact constant-factor unit conversion of `spherical_area_msh` / `area_km2`. |
| `area_disagreement` | Numerical / unit check | [Verification](../VERIFICATION.md), [Case Study 1](../gallery/solar-cycles.md) | Relative difference between Jacobian and spherical-corner estimators (max `4.1 × 10⁻⁵` across 466 whole spots in 2010–2025). |
| `diameter_km` | Literature sanity check | [Case Study 5](../gallery/spot-scaling.md), [6](../gallery/spot-geometry.md) | Equivalent circular diameter reproduced umbral core darkening ($I_{\min}/I_{\mathrm{qs}} \propto D^{-0.73 \pm 0.08}$, $\rho = -0.813$) and no detected viewing-angle trend above `5 MSH` ($\rho = -0.039$, $p = 0.67$) against Kiess et al. (2014) and Mathew et al. (2007). |
| `perimeter_px` | Literature sanity check | [Case Study 6](../gallery/spot-geometry.md) | Ensemble Crofton perimeter–area scaling yields $D_{\mathrm{PA}} = 1.145 \pm 0.019$ ($r = 0.979$, $N = 162$ spots $\ge 50$ px) against Meunier (1999) and Criscuoli et al. (2007). |
| `circularity` | Literature sanity check | [Case Study 6](../gallery/spot-geometry.md), [7](../gallery/morphology.md) | Shows a group-level difference between independent NOAA/SWPC McIntosh symmetric (`s/h`) from asymmetric (`a/k`) penumbrae after controlling for spot area and $\mu$ ($\Delta_{\mathrm{asym}} = -0.155 \pm 0.041$, OLS $p = 2.6 \times 10^{-4}$, HC3 $p = 3.6 \times 10^{-4}$, $N = 78$; residual AUC `0.726`) and varies across Hale classes $\alpha \rightarrow \beta \rightarrow \beta\gamma \rightarrow \delta$ ($H = 21.9$, $p = 6.8 \times 10^{-5}$, $N = 106$). |
| `eccentricity` | Literature sanity check | [Case Study 6](../gallery/spot-geometry.md) | Image-plane best-fit ellipse eccentricity tends to increase toward the limb, consistent with the circular-spot reference $e = \sqrt{1 - \mu^2}$ across $N = 71$ mature spots ($\rho = -0.500$, $p = 9.1 \times 10^{-6}$; near-limb median `0.906` vs. `0.923`). |
| `orientation_deg` | Literature sanity check | [Case Study 7](../gallery/morphology.md) | Image-plane major axis preferentially aligns with the local spherical limb tangent $(\theta_{\mathrm{deg}} + 90^\circ) \bmod 180^\circ$ toward the limb ($\rho = +0.473$, $p = 6.0 \times 10^{-23}$, $N = 386$ spots $\ge 5\,\mathrm{MSH}$; near-limb median offset `4.6°`, `90.9% < 20°`, East `5.1°` / West `2.3°`) and has no detected departure from uniform offsets at disc centre (`40.7°`, KS $p = 0.38$); sign-inversion fault-injection control supports the relative angle convention (`4.6° → 32.0°`). |
| `umbra_count` | Literature sanity check | [Case Study 1](../gallery/solar-cycles.md), [6](../gallery/spot-geometry.md) | Group umbra count scales as $N_{\mathrm{umbrae}} \propto A_{\mathrm{group}}^{0.51 \pm 0.19}$ ($p = 0.014$, $N = 31$), consistent with Mandal et al. (2021) (`0.58`). |
| `umbra_fraction` | Literature sanity check | [Case Study 1](../gallery/solar-cycles.md), [2](../gallery/cross-catalog.md) | Observed similar area-weighted fractions between cycles (`0.211` C24 vs. `0.222` C25 for spots $\ge 100\,\mathrm{MSH}$, $N = 22$ large spots) and size decrease ($\rho = -0.716$); mature-group median umbral area ratios are near 1.01 for HMIDD and DPD, with appreciable individual scatter, while catalogue differences in the non-umbral component accompany differences in $A_u / A_{\mathrm{ws}}$ (`DPD 0.142 → HMIDD 0.206 → SSC 0.277` across 17 common groups). |
| `has_umbra` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 1](../gallery/solar-cycles.md), [6](../gallery/spot-geometry.md), [2](../gallery/cross-catalog.md) | Exact boolean indicator (`umbra_count > 0`) of `umbra_count` and `umbra_fraction`; verified in segmentation tests. |
| `solidity` | Literature sanity check | [Case Study 6](../gallery/spot-geometry.md), [7](../gallery/morphology.md) | Shows a group-level difference between McIntosh symmetric (`s/h`) from asymmetric (`a/k`) penumbrae after controlling for area and $\mu$ ($\Delta_{\mathrm{asym}} = -0.063 \pm 0.018$, OLS $p = 8.7 \times 10^{-4}$, HC3 $p = 1.2 \times 10^{-3}$, $N = 78$; less size-sensitive within mature penumbrae than `circularity` or `convexity`) and varies across Hale classes $\alpha \rightarrow \beta \rightarrow \beta\gamma \rightarrow \delta$ ($H = 18.1$, $p = 4.1 \times 10^{-4}$, $N = 106$). |
| `convexity` | Literature sanity check | [Case Study 6](../gallery/spot-geometry.md), [7](../gallery/morphology.md) | Shows a group-level difference between McIntosh symmetric (`s/h`) from asymmetric (`a/k`) penumbrae after controlling for area and $\mu$ ($\Delta_{\mathrm{asym}} = -0.090 \pm 0.023$, OLS $p = 2.6 \times 10^{-4}$, HC3 $p = 3.5 \times 10^{-4}$, $N = 78$; residual AUC `0.734`) and varies across Hale classes $\alpha \rightarrow \beta \rightarrow \beta\gamma \rightarrow \delta$ ($H = 21.2$, $p = 9.5 \times 10^{-5}$, $N = 106$). |

### Intensity and photometry (10)

| Parameter | Status | Case study / reference | Notes |
| --- | --- | --- | --- |
| `sum` | Numerical / unit check | [Verification](../VERIFICATION.md) | Summed pixel values verified in controlled-input tests. |
| `mean` | Literature sanity check | [Case Study 5](../gallery/spot-scaling.md) | Mean relative continuum intensity (`mean / background_intensity`) darkens monotonically with spot area ($\rho = -0.329$, $p = 1.5 \times 10^{-11}$, $N = 399$; Mathew et al. 2007). |
| `min` | Literature sanity check | [Case Study 5](../gallery/spot-scaling.md) | Minimum relative intensity (`min / background_intensity`) reproduces core darkening with flux ($\rho = -0.842$) and size ($\rho = -0.813$), darkest observed value `0.055 I_qs`, and no detected Cycle 24/25 difference ($p = 0.95$) vs. Kiess et al. (2014) and Mathew et al. (2007). |
| `max` | Numerical / unit check | [Verification](../VERIFICATION.md) | Maximum intensity/field verified in controlled-input tests. |
| `std` | Numerical / unit check | [Verification](../VERIFICATION.md) | Standard deviation verified in controlled-input tests. |
| `background_intensity` | Literature sanity check | [Case Study 5](../gallery/spot-scaling.md) | Local quiet-Sun reference enables comparison of $I_{\min}/I_{\mathrm{qs}}$ with Kiess et al. (2014) (`0.055` vs. `0.06` darkest observed values; no detected cycle difference, $p = 0.95$); fitted brightness–flux exponents differ. |
| `intensity_contrast` | Literature sanity check | [Case Study 1](../gallery/solar-cycles.md), [5](../gallery/spot-scaling.md) | Relative continuum contrast reproduces expected darkening with increasing spot area ($\rho = -0.329$, $p = 1.5 \times 10^{-11}$, median `-0.300`, $N = 399$). |
| `boundary_intensity` | Numerical / unit check | [Verification](../VERIFICATION.md) | Mean intensity along feature perimeter; checked in roundtrip tests. |
| `intensity_skewness` | Not yet tested | — | Third standardised moment of continuum intensity. |
| `intensity_excess_kurtosis` | Not yet tested | — | Excess kurtosis of continuum intensity. |

### Photospheric magnetic measurements on spot masks (11)

| Parameter | Status | Case study / reference | Notes |
| --- | --- | --- | --- |
| `positive_flux_mx` | Literature sanity check | [Case Study 5](../gallery/spot-scaling.md) | Exact conservation with `negative_flux_mx` and `unsigned_flux_mx` (`0.0` relative error) and single-spot unipolarity across $N = 399$ disc-interior spots. |
| `negative_flux_mx` | Literature sanity check | [Case Study 5](../gallery/spot-scaling.md) | Exact conservation with `positive_flux_mx` and `unsigned_flux_mx` (`0.0` relative error) and single-spot unipolarity across $N = 399$ disc-interior spots. |
| `signed_flux_mx` | Literature sanity check | [Case Study 1](../gallery/solar-cycles.md) | Net signed flux inside spot masks reproduced Hale’s polarity law across Cycles 24 & 25 (`31/33 = 93.9%` Hale-obeying bipolar spot groups, `90.0%` agreement with magnetogram centroids). |
| `unsigned_flux_mx` | Literature sanity check | [Case Study 5](../gallery/spot-scaling.md) | Reproduced near-linear flux–area scaling $\Phi = (2.68 \pm 0.06) \times 10^{19}\,S^{0.998 \pm 0.010}\,\mathrm{Mx}$ ($r = 0.980$, $N = 399$) vs. Muñoz-Jaramillo et al. (2015) and Tlatov & Pevtsov (2014); radial-approximation limb over-correction ($\rho = -0.63$) documented. |
| `magnetic_x_px` | Not yet tested | — | Flux-weighted x-centroid inside feature mask. |
| `magnetic_y_px` | Not yet tested | — | Flux-weighted y-centroid inside feature mask. |
| `flux_imbalance` | Literature sanity check | [Case Study 5](../gallery/spot-scaling.md) | Confirmed `94.7%` single-spot unipolarity ($\lvert\text{FI}\rvert > 0.8$, median `1.000`); `2.8%` mixed-polarity ($\delta$-like) spots show reduced circularity (`0.77` vs. `0.91`). |
| `centroid_offset_px` | Not yet tested | [Case Study 6](../gallery/spot-geometry.md) | Scales strongly with spot size ($\rho = +0.856$, $N = 399$, median `0.13 px`); awaits direct published benchmark comparison. |
| `boundary_field_g` | Numerical / unit check | [Verification](../VERIFICATION.md) | Mean field along feature boundary; positivity checked in roundtrip tests. |
| `field_skewness` | Not yet tested | — | Third standardised moment of magnetic field inside feature mask. |
| `field_excess_kurtosis` | Not yet tested | — | Excess kurtosis of magnetic field inside feature mask. |

### Neural diagnostics (2)

| Parameter | Status | Case study / reference | Notes |
| --- | --- | --- | --- |
| `nn_mean_probability` | Not yet tested | — | Mean U-Net whole-spot probability inside feature mask. |
| `nn_boundary_probability` | Not yet tested | — | Mean U-Net probability along feature boundary. |

---

## Optional potential-field model tables (36 tracked parameters)

### `magnetic_structure` (14)

| Parameter | Status | Case study / reference | Notes |
| --- | --- | --- | --- |
| `polarity_separation_mm` | Literature sanity check | [Case Study 9](../gallery/modelling.md), [10](../gallery/flux-scaling.md), [1](../gallery/solar-cycles.md) | Used in the critical-height relationship across 28 bipolar ARs (`ssc 0.3.1.dev1+`, active-flux mask $\lvert B_{\text{smooth}}\rvert \ge 100\,\text{G}$) against Wang et al. (2017) and James et al. (2022, 2024), and used to select bipolar ARs across 2010–2025. |
| `pil_length_mm` | Literature sanity check | [Case Study 9](../gallery/modelling.md) | Active-region PIL length (`ssc 0.3.1.dev1+`) verified on analytic bipoles, quiet-Sun rejection, and 28 bipolar ARs. |
| `active_unsigned_flux_mx` | Literature sanity check | [Case Study 10](../gallery/flux-scaling.md), [1](../gallery/solar-cycles.md), [2](../gallery/cross-catalog.md), [8](../gallery/magnetic-complexity.md) | Compared with HMI vector SHARP `USFLUX` (median signed relative difference −3.4%, median absolute relative difference 11.2%, $r = 0.98$); follows published scaling trends within the stated modelling range, tracks WDC-SILSO V2.0 daily $S_N$ across Cycles 24 & 25 ($r = 0.838$, $\rho = 0.886$ over $N = 193$ non-withheld slots; `15` all-withheld slots audited as `NaN`), correlates with DPD area (log–log $r = 0.810$, $N = 275$), and separates NOAA Hale classes ($8.3\times$, $H = 116.6$). |
| `active_positive_flux_mx` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 10](../gallery/flux-scaling.md), [1](../gallery/solar-cycles.md) | Positive component of checked `active_unsigned_flux_mx` on the identical $\lvert B_{\text{smooth}}\rvert \ge 100\,\text{G}$ active mask; uniform-patch values, quiet-Sun rejection, and flux conservation verified in `test_active_region_flux_excludes_quiet_sun`. |
| `active_negative_flux_mx` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 10](../gallery/flux-scaling.md), [1](../gallery/solar-cycles.md) | Negative component (retaining sign) of checked `active_unsigned_flux_mx` on the identical $\lvert B_{\text{smooth}}\rvert \ge 100\,\text{G}$ active mask; quiet-Sun rejection and flux conservation verified in `test_active_region_flux_excludes_quiet_sun`. |
| `active_signed_flux_mx` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 10](../gallery/flux-scaling.md) | Exact signed sum (`active_positive_flux_mx + active_negative_flux_mx`) verified in `test_active_region_flux_excludes_quiet_sun`; note that net signed flux is more sensitive to near-limb $B_{\mathrm{LOS}}/\mu$ projection bias than `active_unsigned_flux_mx`. |
| `strong_pil_length_mm` | Literature sanity check | [Verification](../VERIFICATION.md), [Case Study 8](../gallery/magnetic-complexity.md) | Fine-scale ($\lvert\nabla_h B_z\rvert \ge 50\,\text{G/Mm}$) PIL length has increasing medians across NOAA/SWPC Hale complexity classes ($\alpha \to \beta \to \beta\gamma \to \delta$, $N = 404$ non-withheld HARPs within $\lvert\mathrm{lon}\rvert \le 60^\circ$: Kruskal–Wallis $H = 137.2$, $p = 1.5 \times 10^{-29}$, `11.0×` jump `32.8 → 362.0 Mm`; Schrijver 2007); robust to $\lvert\mathrm{lon}\rvert \le 45^\circ$ withholding check (`12.3×`, `4.6%` withheld). |
| `near_strong_pil_flux_mx` | Literature sanity check | [Verification](../VERIFICATION.md), [Case Study 8](../gallery/magnetic-complexity.md) | Operational analogue of Schrijver (2007)’s $R$ (flux within `15 Mm` of strong PIL): has increasing medians across NOAA Hale classes ($N = 404$, $H = 131.8$, $p = 2.2 \times 10^{-28}$, `8.2×` jump `3.14 → 25.65 × 10²¹ Mx`; `8.4×` for $\lvert\mathrm{lon}\rvert \le 45^\circ$); tests complexity ordering rather than flare-forecast skill. |
| `tilt_deg` | Literature sanity check | [Case Study 1](../gallery/solar-cycles.md) | Directly reproduced Joy’s law across $N = 410$ Hale-obeying bipolar ARs ($\gamma = (24.7 \pm 3.3)^\circ \sin\lvert\lambda\rvert$, raw North mean `-6.3°` vs. South `+6.7°`, 32.0% anti-Joy; Wang & Sheeley 1989; Stenflo & Kosovichev 2012; Li & Ulrich 2012). |
| `flux_imbalance` | Numerical / unit check | [Verification](../VERIFICATION.md) | Full-ROI flux imbalance verified in `test_pil`. |
| `domain_imbalance` | Numerical / unit check | [Verification](../VERIFICATION.md) | Padded-domain flux imbalance checked against `flux_imbalance` warning threshold (`0.1`). |
| `mean_gradient_g_mm` | Literature sanity check | [Case Study 8](../gallery/magnetic-complexity.md) | Mean horizontal gradient of unsmoothed $B_z$ over the HARP ROI has increasing medians across NOAA Hale classes ($N = 404$, $H = 85.8$, $p = 1.8 \times 10^{-18}$, `39.8 → 49.6 G/Mm`, `1.25×`; Schrijver 2007); dynamic range is compressed by full-ROI quiet-Sun averaging compared with PIL-restricted metrics. |
| `latitude_deg` | Literature sanity check | [Case Study 1](../gallery/solar-cycles.md), [2](../gallery/cross-catalog.md) | Remapped plane centre Stonyhurst latitude reproduced Spörer’s butterfly diagram & equatorward drift across Cycles 24 (`-1.63 ± 0.11 °/yr`) and 25 (`-1.96 ± 0.21 °/yr`, $N = 1,045$; Hathaway 2015) and agrees with Debrecen DPD (`+0.01°` median, $r = 0.990$, $N = 408$). |
| `longitude_deg` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 1](../gallery/solar-cycles.md), [2](../gallery/cross-catalog.md) | Remapped plane centre Stonyhurst longitude from the exact same `pixel_to_world(...).heliographic_stonyhurst` transform as `catalog.lcm_deg` and `magnetic_structure.latitude_deg` (used for $\lvert\mathrm{lon}\rvert \le 60^\circ$ and $\le 45^\circ$ disc-interior selection). |

### `potential_field` (17)

| Parameter | Status | Case study / reference | Notes |
| --- | --- | --- | --- |
| `mean_bz` | Numerical / unit check | [Verification](../VERIFICATION.md) | Exact Fourier mode, DC mode, and lower-boundary recovery verified to $< 2 \times 10^{-13}$. |
| `mean_bh` | Numerical / unit check | [Verification](../VERIFICATION.md) | Horizontal field components verified against analytic harmonics and divergence/curl residuals. |
| `mean_b` | Numerical / unit check | [Verification](../VERIFICATION.md) | Total potential field magnitude derived from verified `(Bx, By, Bz)`. |
| `mean_abs_bz` | Not yet tested | — | Mean $\lvert B_z(h)\rvert$ over footprint. |
| `max_b` | Not yet tested | — | Peak total field magnitude at height $h$. |
| `std_b` | Not yet tested | — | Standard deviation of $\lvert B(h)\rvert$ over footprint. |
| `positive_flux_mx` | Not yet tested | — | Unthresholded positive vertical flux through fixed column at height $h$. |
| `negative_flux_mx` | Not yet tested | — | Unthresholded negative vertical flux through fixed column at height $h$. |
| `signed_flux_mx` | Not yet tested | — | Net vertical flux through fixed column at height $h$. |
| `unsigned_flux_mx` | Not yet tested | [Case Study 10](../gallery/flux-scaling.md) | Unthresholded fixed-column unsigned vertical flux at height $h$ (includes ~42% median quiet-Sun floor across the rectangular HARP ROI at $h = 0$; use `magnetic_structure.active_unsigned_flux_mx` for active-region flux). |
| `flux_imbalance` | Not yet tested | — | Flux imbalance at height $h$. |
| `inclination_deg` | Not yet tested | — | Mean acute inclination angle to local vertical at height $h$. |
| `energy_density` | Numerical / unit check | [Verification](../VERIFICATION.md) | Mean $B^2/(8\pi)$ checked in roundtrip energy monotonicity tests. |
| `magnetic_pressure` | Numerical / unit check | [Verification](../VERIFICATION.md) | Identical to `energy_density` in Gaussian cgs. |
| `potential_energy_erg` | Numerical / unit check | [Verification](../VERIFICATION.md) | Monotonic trapezoidal height integral verified in `test_model_roundtrip`. |
| `polarity_separation_mm` | Not yet tested | — | Unthresholded opposite-polarity centroid separation at height $h$. |
| `mean_gradient_g_mm` | Numerical / unit check | [Verification](../VERIFICATION.md) | Mean $\lvert\nabla_h B_z(h)\rvert$ over footprint; gradient derivatives verified in `test_boundary_divergence_and_curl`. |

### `decay_index` (5)

| Parameter | Status | Case study / reference | Notes |
| --- | --- | --- | --- |
| `pil_mean_bh` | Literature sanity check | [Case Study 9](../gallery/modelling.md) | Mean horizontal field along the active PIL is used in the decay-index calculation; the two critical-height averaging orders have a mean difference below `0.1 Mm` for the selected 28 regions. |
| `decay_index` | Literature sanity check | [Case Study 9](../gallery/modelling.md) | Exact log-derivative verified in `test_reference_heights` and across 28 ARs in Case Study 9. |
| `h15_mm` | Literature sanity check | [Case Study 9](../gallery/modelling.md), [10](../gallery/flux-scaling.md) | Observed population-level relationships reported by Wang et al. (2017) and James et al. (2022, 2024): $h_{1.5}$–$d$ (`(0.54 ± 0.07) d + (4.4 ± 4.9) Mm`, $r = 0.82$) and $h_{1.5}$–$\bar{\Phi}$ ($\bar{\Phi}^{0.34 \pm 0.08}$, $r = 0.66$ within planar limit) across 28 bipolar ARs, plus `< 1%` analytic buried-bipole check. |
| `h10_mm` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 9](../gallery/modelling.md), [10](../gallery/flux-scaling.md) | Identical upward-crossing interpolation on the checked `decay_index` profile at $n = 1.0$ (exact recovery verified in `test_reference_heights`). |
| `h20_mm` | Equivalent check | [Verification](../VERIFICATION.md), [Case Study 9](../gallery/modelling.md), [10](../gallery/flux-scaling.md) | Identical upward-crossing interpolation on the checked `decay_index` profile at $n = 2.0$ (exact recovery verified in `test_reference_heights`). |

---

## Contributing a parameter check

New sanity checks against published literature are welcome under the same scientific standards as [Case Studies 1–10](../gallery/index.md): verify the original paper’s definitions directly, document observation selection before checking agreement, report discrepancies openly, and record the exact SSC version, commit, and inputs. See [Contributing](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CONTRIBUTING.md) and [3. Guidance for AI agents](../ai/agents.md).

[Verification overview](index.md) · [← Known limitations](../KNOWN_ISSUES.md)
