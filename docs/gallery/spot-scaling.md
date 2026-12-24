# 6. Sunspot scaling: Magnetic flux, darkness, morphology, and foreshortening

**May 2010 – December 2025 (Solar Cycles 24 & 25)** · 27 full-SSC U-Net snapshots (`466` whole spots across `66` unique NOAA active regions; `399` disc-interior spots with $\mu \ge 0.5$) + 212 Tier-1 HARP snapshots (`725` HARPs within $|\mathrm{lon}| \le 60^\circ$) · `ssc 0.3.2.dev1`

Beyond global solar-cycle patterns, individual sunspots obey tight empirical laws linking their **magnetic flux**, **continuum darkness**, **boundary geometry**, **within-group dominance**, and **viewing-angle projection**. Reusing the exact pre-registered 2010–2025 archive from [Case Study 5](solar-cycles.md) lets us evaluate **12 additional spot-catalogue parameters** against independent published benchmarks—while also quantifying the radial-approximation limb over-correction in spot-mask magnetic flux.

Read [3. Area, coordinates, and magnetic flux](../science/measurements.md) and the [Data dictionary](../DATA_DICTIONARY.md) for the exact column definitions.

## Spot magnetic flux scales linearly with area—and reveals radial-approximation limb bias

Using SDO/HMI white-light and magnetogram records, [Muñoz-Jaramillo et al. (2015)](https://doi.org/10.1088/0004-637X/800/1/48) and Tlatov & Pevtsov (2014, *Solar Physics* 289, 1143) showed that whole-spot magnetic flux scales nearly linearly with spot area: $\Phi = (1.95 \pm 0.14) \times 10^{19}\,S^{(0.98 \pm 0.01)}\,\mathrm{Mx}$ ($S$ in MSH).

![SSC spot unsigned radial flux versus whole-spot area (N = 399, r = 0.980) compared with Muñoz-Jaramillo et al. (2015), alongside the centre-to-limb radial-approximation bias for mature spots >= 20 MSH.](../assets/spot-scaling-flux-area.svg)

*Figure 1. (a) SSC spot unsigned radial flux (`unsigned_flux_mx`) versus whole-spot area (`area_msh`) for all $N = 399$ disc-interior spots ($\mu \ge 0.5$), comparing SSC’s power-law fit (orange) with Muñoz-Jaramillo et al. (2015) (dashed grey). (b) Effective mean vertical field $\langle|B_z|\rangle = \Phi_{\mathrm{spot}}/A$ (`unsigned_flux_mx / area_km2`) versus viewing cosine $\mu$ for mature spots ($\ge 20\,\mathrm{MSH}$, $N = 55$), showing the systematic rise toward the limb from the $B_{\mathrm{LOS}}/\mu$ radial approximation.*

- **Near-linear scaling (`unsigned_flux_mx`, `area_km2`, `diameter_km`):** Across all $N = 399$ disc-interior spots ($\mu \ge 0.5$), SSC yields
  $$\Phi_{\mathrm{spot}} = (2.68 \pm 0.06) \times 10^{19}\,S^{(0.998 \pm 0.010)}\,\mathrm{Mx} \qquad (r = 0.980)$$
  with median effective vertical field $\langle|B_z|\rangle = 980\,\mathrm{G}$ (IQR `825–1068 G`). The power-law exponent matches Muñoz-Jaramillo et al. (2015) (`0.98 ± 0.01`) within $1.3\sigma$; the `1.37×` higher prefactor stems from SSC’s $1/\mu$ radial-field conversion (scaling $\Phi_{\mathrm{spot}}$ back by $\mu$ gives $(2.18 \pm 0.05) \times 10^{19}\,S^{0.987 \pm 0.011}\,\mathrm{Mx}$, within `12%`).
- **Exact flux conservation and spot unipolarity (`positive_flux_mx`, `negative_flux_mx`, `flux_imbalance`):** Across all 466 spots, `positive_flux_mx + |negative_flux_mx|` matches `unsigned_flux_mx` to machine precision (`0.0` relative error). Exactly **`94.7%`** of disc-interior spots are strongly unipolar ($|\text{flux\_imbalance}| > 0.8$, median `1.000`; `201` positive-dominant vs. `198` negative-dominant), while the `2.8%` mixed-polarity ($\delta$-like) spots ($|\text{flux\_imbalance}| < 0.5$) are markedly less circular (median `circularity` `0.769` vs. `0.912`).
- **Quantified caveat—radial-approximation limb bias:** Among mature spots ($\ge 20\,\mathrm{MSH}$, $N = 55$), $\langle|B_z|\rangle$ increases systematically toward the limb (Spearman $\rho = -0.63$, $p = 3.1 \times 10^{-7}$), rising from a disc-centre median of **`711 G`** ($\mu \ge 0.85$) to **`~1010 G`** near $\mu \approx 0.6$, while the unadjusted LOS proxy $\mu\langle|B_z|\rangle$ decreases toward the limb ($\rho = +0.49$, $p = 1.6 \times 10^{-4}$). Because penumbral fields are strongly inclined, dividing $B_{\mathrm{LOS}}$ by $\mu$ over-corrects transverse projections away from disc centre—demonstrating why SSC marks spot-mask radial flux as experimental and why radial-flux comparisons should stay near disc centre ($\mu \ge 0.8$).

## Sunspot core darkness versus magnetic flux, diameter, and solar cycle

In space-based continuum photometry, larger and more strongly magnetised sunspots have systematically darker umbral cores, while the brightness–size relation remains invariant across solar cycles ([Mathew et al. 2007](https://arxiv.org/abs/astro-ph/0701401); [Kiess, Rezaei & Schmidt 2014](https://doi.org/10.1051/0004-6361/201321119)). On 205 manually selected mature Cycle 24 HMI spots ($\mu \ge 0.5$), Kiess et al. (2014, Table 1) found $I_{\min}/I_{\mathrm{qs}} = (0.368 \pm 0.012)\,(\Phi / 10^{21}\,\mathrm{Mx})^{-0.586 \pm 0.017}$ with darkest umbrae reaching `~0.06 I_qs`.

![Minimum relative continuum intensity versus total spot magnetic flux (compared with Kiess et al. 2014) and versus equivalent spot diameter across Solar Cycles 24 and 25.](../assets/spot-scaling-darkness.svg)

*Figure 2. (a) Minimum relative continuum intensity $I_{\min}/I_{\mathrm{qs}}$ (`min / background_intensity`) versus total spot magnetic flux for all $N = 399$ spots ($\mu \ge 0.5$), comparing SSC’s mature-spot power-law fit (orange) with Kiess, Rezaei & Schmidt (2014) (dashed red). (b) $I_{\min}/I_{\mathrm{qs}}$ versus equivalent spot diameter (`diameter_km` in Mm), coloured by Solar Cycle 24 (blue circles) and Cycle 25 (orange triangles).*

- **Strong monotonic darkening (`min`, `mean`, `background_intensity`, `diameter_km`):** Across all $N = 399$ disc-interior spots, $I_{\min}/I_{\mathrm{qs}}$ correlates tightly with both magnetic flux (**Spearman $\rho = -0.842$**, $p = 2.6 \times 10^{-108}$) and area/diameter (**$\rho = -0.813$**, $p = 1.9 \times 10^{-95}$). Median $I_{\min}/I_{\mathrm{qs}}$ drops from **`0.602`** (`< 20 MSH`) to **`0.244`** (`≥ 20 MSH`) to **`0.164`** (`≥ 100 MSH`), and mean relative intensity (`mean / background_intensity`) likewise darkens with spot area ($\rho = -0.329$, $p = 1.5 \times 10^{-11}$). The darkest spot in the sample—NOAA 11899 on 17 November 2013 (`638.4 MSH`, diameter `49.7 Mm`)—reaches **`I_min / I_qs = 0.055`**, matching Kiess et al. (2014)’s `0.06` floor.
- **Comparison with Kiess et al. (2014):** Fitting a nonlinear power law to mature spots ($\ge 20\,\mathrm{MSH}$, $N = 55$) yields
  $$I_{\min}/I_{\mathrm{qs}} = (0.310 \pm 0.010)\,\left(\frac{\Phi_{\mathrm{spot}}}{10^{21}\,\mathrm{Mx}}\right)^{-0.396 \pm 0.042} \qquad (\rho = -0.820,\; p = 1.8 \times 10^{-14})$$
  and $I_{\min}/I_{\mathrm{qs}} \propto D^{-0.73 \pm 0.08}$ against equivalent diameter. The shallower flux exponent (`-0.40` vs. `-0.59`) reflects two transparent methodological differences: Kiess et al. inverted vector VFISV $B_z$ on manually selected simple single-umbra spots, whereas SSC’s automated sample includes multi-umbra spots (whose flux is distributed across multiple cores) and applies the $1/\mu$ radial factor.
- **Cycle-to-cycle invariance:** For mature spots ($\ge 20\,\mathrm{MSH}$, $\mu \ge 0.5$), Cycle 24 (`median 0.250`, $N = 20$) and Cycle 25 (`median 0.241`, $N = 35$) are statistically indistinguishable (Mann–Whitney $p = 0.951$), consistent with Mathew et al. (2007) and Kiess et al. (2014).

## Morphology, perimeter–area fractal scaling, and within-group dominance

Across three multi-cycle white-light catalogues (Debrecen, Kislovodsk, Pulkovo), [Mandal, Krivova, Cameron & Solanki (2021)](https://arxiv.org/abs/2104.03534) found that in multi-spot groups ($A_{\mathrm{group}} \ge 30\,\mathrm{MSH}$), the single largest spot occupies a median **`R = 0.58–0.60`** of total group area (Debrecen median `0.59`, IQR `0.49–0.74`), while total umbra count scales as $N_{\mathrm{umbrae}} \propto A_{\mathrm{group}}^{0.58}$. Meanwhile, perimeter–area scaling ($P \propto A^{D_{\mathrm{PA}}/2}$) and shape indices track how sunspot boundaries grow more irregular with size ([Meunier 1999](https://doi.org/10.1086/307050); [Criscuoli et al. 2007](https://doi.org/10.1051/0004-6361:20065951)).

![Ensemble perimeter-area scaling (D_PA = 1.145), binned shape complexity indices versus spot area, and largest-spot group area fraction R compared with Mandal et al. (2021).](../assets/spot-scaling-morphology.svg)

*Figure 3. (a) Ensemble Crofton perimeter (`perimeter_px`) versus pixel area (`n_pixels`) for resolved spots ($\ge 50$ px, $\mu \ge 0.5$, $N = 162$), giving $D_{\mathrm{PA}} = 1.145 \pm 0.019$ above the Euclidean circle reference ($D = 1.00$). (b) Binned medians of `circularity`, `solidity`, and `convexity` versus `area_msh` ($N = 399$). (c) Largest-spot area fraction $R = A_{\mathrm{big}}/A_{\mathrm{group}}$ for multi-spot groups $\ge 30\,\mathrm{MSH}$ ($N = 26$) compared against Mandal et al. (2021)’s Debrecen median (`0.59`) and IQR (`[0.49, 0.74]`).*

- **Within-group spot dominance (`area_msh`, `umbra_count`):** On $N = 26$ multi-spot groups with $A_{\mathrm{group}} \ge 30\,\mathrm{MSH}$ ($\mu \ge 0.5$), SSC measures median **`R = 0.589`** (mean `0.645`, IQR `0.452–0.882`), matching Mandal et al. (2021)’s Debrecen median (`0.59`, mean `0.62`). The secondary snapshot peak near $R \approx 0.95$ matches the evolutionary signature Mandal et al. (2021, Fig. 2b) documented in instantaneous (untracked) catalogues when a leading spot outlives decaying trailing spots. Total umbra count scales as $N_{\mathrm{umbrae}} \propto A_{\mathrm{group}}^{0.51 \pm 0.19}$ ($N = 31$, $p = 0.014$), consistent within $0.4\sigma$ of `0.58`.
- **Perimeter–area scaling and shape indices (`perimeter_px`, `circularity`, `solidity`, `convexity`, `centroid_offset_px`):** Ensemble Crofton perimeter–area scaling yields **$D_{\mathrm{PA}} = 1.145 \pm 0.019$** ($r = 0.979$, $N = 162$ spots $\ge 50$ px, $\mu \ge 0.5$; `1.128 ± 0.021` for $\mu \ge 0.7$), consistent with smooth penumbral envelopes at HMI’s ~1″ resolution (contrast $D \approx 1.2\text{–}1.6$ for fragmented magnetogram/Ca II K patches in Meunier 1999 and Criscuoli et al. 2007). Larger spots become monotonically less circular (`circularity` $\rho = -0.837$, $p = 5.2 \times 10^{-106}$), less solid (`solidity` $\rho = -0.703$), less convex (`convexity` $\rho = -0.778$), and develop larger geometric-to-magnetic `centroid_offset_px` ($\rho = +0.856$, $p = 1.1 \times 10^{-115}$).

## Centre-to-limb foreshortening invariance, ellipse projection, and E–W symmetry

If SSC’s spherical coordinates (`mu`, `lcm_deg`) and Jacobian area de-projection (`area_msh`, `diameter_km`) are consistent across the disc, then above the pixel-detection limit: (1) de-projected spot areas should not trend with $\mu$, (2) image-plane `eccentricity` should track the spherical projection floor $e(\mu) = \sqrt{1 - \mu^2}$, and (3) east–west counts within $|\mathrm{lcm}| \le 60^\circ$ should be symmetric within sampling noise (Maunder 1907, *MNRAS* 67, 451).

![De-projected area versus viewing cosine mu, image-plane ellipse eccentricity compared with sqrt(1 - mu^2), and East-West symmetry of central meridian distance lcm_deg.](../assets/spot-scaling-geometry.svg)

*Figure 4. (a) De-projected `area_msh` versus viewing cosine $\mu$, separating limb-censored small pores (`< 5 MSH`, grey) from the complete sample (`≥ 5 MSH`, blue, binned median in orange). (b) Image-plane `eccentricity` versus $\mu$ for mature spots ($\ge 20\,\mathrm{MSH}$, $N = 71$) overlaid with the exact spherical projection law for circular spots $e = \sqrt{1 - \mu^2}$ (dashed red). (c) East–West `lcm_deg` distribution across $|\mathrm{lcm}| \le 60^\circ$ for Tier 1 HARPs ($N = 725$) and Tier 2 spots ($N = 402$).*

- **Area foreshortening invariance (`area_msh`, `diameter_km`, `mu`):** Including tiny `< 5 MSH` pores produces an apparent negative trend between `area_msh` and $\mu$ ($\rho = -0.208$, $p = 5.8 \times 10^{-6}$) purely from near-limb pixel censoring. Above the `5 MSH` completeness floor ($\mu \ge 0.5$, $N = 120$), de-projected `area_msh` and `diameter_km` are flat against both $\mu$ (**$\rho = -0.039$, $p = 0.67$**) and $|\mathrm{lcm}|$ (**$\rho = +0.069$, $p = 0.46$**).
- **Spherical ellipse projection (`eccentricity`, `mu`):** Across all $N = 71$ mature spots ($\ge 20\,\mathrm{MSH}$, $0.22 \le \mu \le 1.0$), image-plane `eccentricity` tracks the spherical foreshortening prediction ($\rho = -0.500$, $p = 9.1 \times 10^{-6}$): near the limb ($\mu < 0.5$, $N = 16$) median `eccentricity` is **`0.906`** versus the circular-spot geometric prediction **`0.923`**; at mid-disc ($0.5 \le \mu < 0.7$, $N = 13$) it is **`0.749`** versus **`0.784`**; near disc centre ($\mu \ge 0.85$, $N = 31$) it settles at **`0.622`** (above the circular floor `0.441` due to intrinsic spot elongation).
- **East–West symmetry (`lcm_deg`):** Within $|\mathrm{lcm}| \le 60^\circ$, counts are symmetric within finite-sample Poisson scatter: Tier 1 HARPs `381` East vs. `344` West (`(E−W)/(E+W) = +0.051`, binomial $p = 0.18$) and Tier 2 spots `191` East vs. `211` West (`-0.050`, $p = 0.34$).

## What this sanity check verifies—and what it flags

Reusing the archived 2010–2025 `ssc 0.3.2.dev1` dataset with zero parameter tuning confirms **12 additional spot-catalogue parameters** against published studies and spherical geometry:

- **Photospheric spot magnetism:** Near-linear flux–area scaling ($\Phi \propto S^{0.998 \pm 0.010}$, $r = 0.980$), exact positive/negative/unsigned flux conservation, and `94.7%` single-spot unipolarity.
- **Continuum photometry:** Monotonic umbral core darkening down to `0.055 I_qs` ($\rho = -0.842$ vs. flux, $\rho = -0.813$ vs. size) and Cycle 24 → 25 invariance ($p = 0.95$).
- **Morphology & group hierarchy:** Ensemble perimeter–area fractal scaling ($D_{\mathrm{PA}} = 1.145 \pm 0.019$), within-group largest-spot dominance ($R = 0.589$ vs. Debrecen `0.59`), and umbra-count scaling ($N_{\mathrm{umbrae}} \propto A_{\mathrm{group}}^{0.51 \pm 0.19}$).
- **Spherical geometry:** Foreshortening-invariant areas above `5 MSH`, projected pixel-ellipse eccentricity matching $\sqrt{1 - \mu^2}$, and East–West symmetry.

**Practical caveats surfaced by this check:**
1. Restrict spot-mask radial-approximation magnetic flux (`unsigned_flux_mx`) comparisons to near disc centre ($\mu \ge 0.8$) to avoid the $1/\mu$ limb over-correction of inclined penumbral fields ($\rho = -0.63$).
2. Because this archive uses a 27.0-day single-snapshot cadence, it does *not* support Carrington active-longitude migration studies (which require multi-snapshot coverage of all 360° per rotation to avoid `27.0 d` vs. `27.2753 d` beat-frequency aliasing).

[Download the 27-snapshot U-Net spot table (CSV)](../assets/solar-cycles-spots.csv) · [Download the 212-rotation region table (CSV)](../assets/solar-cycles-regions.csv)

**References.**
- E. W. Maunder (1907), *MNRAS* 67, 451.
- N. Meunier (1999), [Fractal Analysis of Michelson Doppler Imager Magnetograms](https://doi.org/10.1086/307050), *ApJ* 515, 801–811.
- S. Criscuoli, M. P. Rast, I. Ermolli, & M. Centrone (2007), [On the reliability of the fractal dimension measure of solar magnetic features and on its variation with solar cycle](https://doi.org/10.1051/0004-6361:20065951), *A&A* 461, 331–341.
- S. K. Mathew, V. Martínez Pillet, S. K. Solanki, & N. A. Krivova (2007), [Properties of sunspots in cycle 23. I. Dependence of brightness on sunspot size and cycle phase](https://arxiv.org/abs/astro-ph/0701401), *A&A* 465, 291–304.
- C. Kiess, R. Rezaei, & W. Schmidt (2014), [Properties of sunspot umbrae observed in cycle 24](https://doi.org/10.1051/0004-6361/201321119), *A&A* 565, A52.
- A. G. Tlatov & A. A. Pevtsov (2014), Bimodal Distribution of Magnetic Fields and Areas of Sunspots, *Solar Physics* 289, 1143–1152.
- A. Muñoz-Jaramillo, R. R. Senkpeil, J. C. Windmueller, et al. (2015), [Small-scale and Global Dynamos and the Area and Flux Distributions of Active Regions, Sunspot Groups, and Sunspots](https://doi.org/10.1088/0004-637X/800/1/48), *ApJ* 800, 48.
- S. Mandal, N. A. Krivova, R. H. Cameron, & S. K. Solanki (2021), [On the size distribution of spots within sunspot groups](https://arxiv.org/abs/2104.03534), *A&A* 652, A96.

Observations courtesy of NASA/SDO and the HMI science team.

[All case studies](index.md) · [← Two solar cycles: Butterfly diagram, Hale’s law, and Joy’s law](solar-cycles.md) · [Next → Cross-catalogue comparison: Debrecen, NOAA/SWPC, and WDC-SILSO](cross-catalog.md)
