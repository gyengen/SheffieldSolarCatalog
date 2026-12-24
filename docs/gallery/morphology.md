# 8. Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation

**May 2010 – December 2025 (Solar Cycles 24 & 25)** · 53 pre-registered 108-day full-disc SDO/HMI snapshots (`47` active, `5` spotless discs, `1` missing HARP; `1,202` whole spots across `155` detected active-region groups; **`143` unique NOAA active regions** matched to independent daily NOAA/SWPC Solar Region Summaries, **`106`** within $\mu \ge 0.5$) · `ssc 0.4.0.dev1` (`Schema 2.5`)

SSC measures four image-plane shape and orientation descriptors on every segmented sunspot mask:

- **`circularity`** ($4\pi N / P^2$) — overall departure from a circle, combining elongation and boundary roughness.
- **`solidity`** ($A / A_{\mathrm{hull}}$) — how completely the spot fills its convex hull (sensitive to deep bays and multi-lobed penumbrae).
- **`convexity`** ($P_{\mathrm{hull}} / P$) — ratio of convex-hull perimeter to mask Crofton perimeter (sensitive to jagged or indented outer boundaries).
- **`orientation_deg`** — principal-axis angle of the image-plane pixel covariance matrix, measured counter-clockwise from solar West (`+x`) towards solar North (`+y`) modulo $180^\circ$.

In [Case Study 6](spot-scaling.md), `circularity`, `solidity`, and `convexity` all decreased monotonically across the full pore-to-spot size range—which is expected, because larger spots have more finely resolved penumbral filaments. That size dependence motivates a more demanding sanity check: **do SSC’s morphology indices separate symmetric from asymmetric sunspots at the same area, and does `orientation_deg` carry the right image-plane angle and sign convention?**

To evaluate all four parameters against independent external classifications and spherical projection geometry without selecting favourite active regions, we completed a uniform **108-day cadence** (`slot_idx % 4 == 0`, four solar rotations apart) across the 2010–2025 SDO/HMI mission (`53` scheduled snapshots), extending the 28 existing stride-4 snapshots from [Case Study 5](solar-cycles.md) with 25 newly processed snapshots under `ssc 0.4.0.dev1`. Because consecutive snapshots sit four solar rotations apart, all **`143` matched active-region groups are distinct NOAA active regions** (zero repeat-rotation appearances).

Read [3. Area, coordinates, and magnetic flux](../science/measurements.md) and the [Data dictionary](../DATA_DICTIONARY.md) for the exact definitions of each column.

## Sampling, matching, and statistical procedure

All statistics, sensitivity checks, and figures are reproduced directly from the archived tables ([morphology-spots-stride4.csv](../assets/morphology-spots-stride4.csv) and [morphology-matched-groups.csv](../assets/morphology-matched-groups.csv)) by the standalone [analysis and figure-generation script](../assets/morphology-analysis.py) without modifying SSC algorithms:

- **Dominant-spot selection:** For each active-region group `(slot_date, noaa)`, we evaluate SSC’s morphology indices on the **largest whole spot** in the group—matching the definition of the second McIntosh letter (`p` in `Zpc`), which classifies the penumbra of the *largest spot* in the sunspot group ([McIntosh 1990](https://doi.org/10.1007/BF00158405)).
- **Independent NOAA/SWPC SRS matching:** Each daily Solar Region Summary issued at `00:30 UT` on day $D+1$ summarises active regions observed on UTC day $D$. Matching on `(obs_date, noaa)` recovers **`143 / 155` detected groups** (`106` at $\mu \ge 0.5$, `79` at $\mu \ge 0.7$). The 12 unmatched HARPs are small or newly emerged/decaying regions absent from the daily operational SRS table.
- **Controlling for spot size and foreshortening:** Because spot size and foreshortening affect image-plane geometry, every symmetric (`s, h`) versus asymmetric (`a, k`) comparison is evaluated both raw (two-sided Mann–Whitney $U$ and rank-biserial ROC-AUC) and **adjusted for $\log_{10}(\text{area\_msh})$ and viewing cosine $\mu$** via ordinary least squares:
  $$y = \beta_0 + \Delta_{\mathrm{asym}}\,\mathbb{I}(\text{asymmetric}) + \beta_A \log_{10}(\text{area\_msh}) + \beta_\mu\,\mu + \varepsilon$$
  paired with a non-parametric Mann–Whitney test on the area-and-$\mu$ regression residuals, plus explicit sensitivity checks for heteroscedasticity (HC3 robust standard errors), nonlinear area curvature ($(\log_{10} A)^2$), non-parametric rank-transformed ANCOVA, and 5,000-resample bootstrap 95% confidence intervals.

## McIntosh penumbral symmetry (`p` in `Zpc`)

In the three-letter modified Zurich / McIntosh classification (`Zpc`; [McIntosh 1990](https://doi.org/10.1007/BF00158405); [Bornmann & Shaw 1994](https://doi.org/10.1007/BF00712882); [McCloskey, Gallagher & Bloomfield 2016](https://doi.org/10.1007/s11207-016-0933-y)), the second letter `p` encodes both the **symmetry** and the **size** (above or below $2.5^\circ$ heliographic diameter) of the largest spot’s penumbra:

- `x` — no penumbra (pores)
- `r` — rudimentary, incomplete penumbra
- `s` — **small, symmetric** mature penumbra ($\le 2.5^\circ$ diameter)
- `a` — **small, asymmetric** mature penumbra ($\le 2.5^\circ$ diameter)
- `h` — **large, symmetric** mature penumbra ($> 2.5^\circ$ diameter)
- `k` — **large, asymmetric** mature penumbra ($> 2.5^\circ$ diameter; typically enclosing multiple umbrae and associated with elevated flare rates; [Bornmann & Shaw 1994](https://doi.org/10.1007/BF00712882))

![SSC dominant-spot circularity, solidity, and convexity grouped by independent NOAA/SWPC McIntosh penumbral class across N = 106 disc-interior active regions.](../assets/morphology-mcintosh-symmetry.svg)

*Figure 1. Distributions of SSC dominant-spot `circularity`, `solidity`, and `convexity` grouped by independent NOAA/SWPC McIntosh penumbral class (`x`, `r`, `s`, `a`, `h`, `k`) across $N = 106$ disc-interior active regions ($\mu \ge 0.5$). Blue boxes mark symmetric mature penumbrae (`s`, `h`); orange boxes mark asymmetric penumbrae (`a`, `k`). Subtitles report the area- and $\mu$-controlled OLS asymmetry shift $\Delta_{\mathrm{asym}}$ across all mature penumbrae ($N = 78$).*

| McIntosh `p` | Description | $N$ | Median `area_msh` | Median eq. diameter | Median `circularity` [IQR] | Median `solidity` [IQR] | Median `convexity` [IQR] | Median `umbra_count` |
| --- | --- | ---: | ---: | ---: | --- | --- | --- | ---: |
| `x` | No penumbra | `15` | `3.3` | `0.30°` | `0.851` `[0.741, 0.921]` | `0.907` `[0.861, 0.931]` | `1.000` `[0.964, 1.000]` | `1.0` |
| `r` | Rudimentary | `13` | `8.2` | `0.46°` | `0.864` `[0.710, 0.896]` | `0.923` `[0.864, 0.935]` | `1.000` `[0.950, 1.000]` | `1.0` |
| **`s`** | **Small symmetric** ($\le 2.5^\circ$) | `37` | `98.5` | `1.61°` | **`0.717`** `[0.617, 0.786]` | **`0.920`** `[0.897, 0.934]` | **`0.903`** `[0.855, 0.949]` | `1.0` |
| **`a`** | **Small asymmetric** ($\le 2.5^\circ$) | `26` | `48.1` | `1.12°` | **`0.640`** `[0.341, 0.791]` | **`0.886`** `[0.801, 0.923]` | **`0.868`** `[0.721, 0.948]` | `1.0` |
| **`h`** | **Large symmetric** ($> 2.5^\circ$) | `3` | `350.2` | `3.03°` | **`0.634`** `[0.460, 0.641]` | **`0.921`** `[0.854, 0.925]` | **`0.839`** `[0.746, 0.857]` | `2.0` |
| **`k`** | **Large asymmetric** ($> 2.5^\circ$) | `12` | `355.8` | `3.06°` | **`0.320`** `[0.222, 0.494]` | **`0.853`** `[0.779, 0.895]` | **`0.652`** `[0.589, 0.754]` | `4.0` |

Three consistent patterns emerge:

1. **McIntosh’s $2.5^\circ$ size threshold:** Using SSC’s equivalent circular diameter ($D_{\mathrm{deg}} = \text{diameter\_km} / 12\,142.3\,\mathrm{km\,deg}^{-1}$), small mature classes (`s`, `a`; $N = 63$) have median diameter **`1.41°`** (`76.0 MSH`), well below $2.5^\circ$, whereas large mature classes (`h`, `k`; $N = 15$) have median diameter **`3.04°`** (`352.5 MSH`), cleanly above $2.5^\circ$ (Mann–Whitney $p = 3.0 \times 10^{-8}$).
2. **Consistent symmetric vs. asymmetric separation across all three metrics:** On the primary disc-interior mature sample ($\mu \ge 0.5$, $N = 78$: `40` symmetric vs. `38` asymmetric, whose median spot areas are already matched at `117.5` vs. `102.6 MSH`, $p = 0.95$), every metric drops in asymmetric penumbrae and strengthens further once area and $\mu$ are controlled:

| Sample & metric | $N_{\mathrm{sym}}$ / $N_{\mathrm{asym}}$ | Raw medians (sym vs. asym) | Raw MW $p$ (AUC) | Area + $\mu$ OLS $\Delta_{\mathrm{asym}}$ | OLS $p$ (HC3 $p$) | Residual MW $p$ (AUC) |
| --- | --- | --- | --- | ---: | --- | --- |
| **Primary ($\mu \ge 0.5$): `circularity`** | `40 / 38` | `0.714` vs. `0.505` | `0.0063` (`0.680`) | **`-0.155 ± 0.041`** | **`2.6 × 10⁻⁴`** (`3.6 × 10⁻⁴`) | `6.0 × 10⁻⁴` (`0.726`) |
| **Primary ($\mu \ge 0.5$): `solidity`** | `40 / 38` | `0.920` vs. `0.879` | `0.0019` (`0.705`) | **`-0.063 ± 0.018`** | **`8.7 × 10⁻⁴`** (`1.2 × 10⁻³`) | `6.9 × 10⁻⁴` (`0.724`) |
| **Primary ($\mu \ge 0.5$): `convexity`** | `40 / 38` | `0.896` vs. `0.808` | `0.0075` (`0.676`) | **`-0.090 ± 0.023`** | **`2.6 × 10⁻⁴`** (`3.5 × 10⁻⁴`) | `3.9 × 10⁻⁴` (`0.734`) |
| *Near disc centre ($\mu \ge 0.7$): `circularity`* | `29 / 29` | `0.717` vs. `0.526` | `0.0040` (`0.721`) | **`-0.197 ± 0.047`** | **`1.2 × 10⁻⁴`** (`1.8 × 10⁻⁴`) | `7.4 × 10⁻⁴` (`0.759`) |
| *Near disc centre ($\mu \ge 0.7$): `solidity`* | `29 / 29` | `0.927` vs. `0.883` | `0.0010` (`0.751`) | **`-0.083 ± 0.022`** | **`4.5 × 10⁻⁴`** (`9.4 × 10⁻⁴`) | `6.6 × 10⁻⁴` (`0.761`) |
| *Near disc centre ($\mu \ge 0.7$): `convexity`* | `29 / 29` | `0.903` vs. `0.816` | `0.0051` (`0.715`) | **`-0.107 ± 0.027`** | **`1.9 × 10⁻⁴`** (`3.2 × 10⁻⁴`) | `6.6 × 10⁻⁴` (`0.761`) |
| *All $\mu$ (no limb cut): `circularity`* | `60 / 49` | `0.649` vs. `0.483` | `0.0072` (`0.650`) | `-0.120 ± 0.032` | `3.1 × 10⁻⁴` (`5.4 × 10⁻⁴`) | `1.4 × 10⁻³` (`0.679`) |
| *All $\mu$ (no limb cut): `solidity`* | `60 / 49` | `0.915` vs. `0.856` | `0.0013` (`0.679`) | `-0.057 ± 0.015` | `1.9 × 10⁻⁴` (`3.2 × 10⁻⁴`) | `8.7 × 10⁻⁴` (`0.686`) |
| *All $\mu$ (no limb cut): `convexity`* | `60 / 49` | `0.905` vs. `0.828` | `0.0026` (`0.668`) | `-0.073 ± 0.019` | `2.8 × 10⁻⁴` (`4.1 × 10⁻⁴`) | `5.7 × 10⁻⁴` (`0.693`) |
| *Small only (`s` vs. `a`, $\mu \ge 0.5$): `circularity`* | `37 / 26` | `0.717` vs. `0.640` | `0.152` (`0.607`) | **`-0.136 ± 0.047`** | **`0.0052`** (`0.0067`) | `0.023` (`0.669`) |
| *Small only (`s` vs. `a`, $\mu \ge 0.5$): `solidity`* | `37 / 26` | `0.920` vs. `0.886` | `0.026` (`0.666`) | **`-0.056 ± 0.020`** | **`0.0067`** (`0.015`) | `0.044` (`0.651`) |
| *Small only (`s` vs. `a`, $\mu \ge 0.5$): `convexity`* | `37 / 26` | `0.903` vs. `0.868` | `0.173` (`0.602`) | **`-0.074 ± 0.026`** | **`0.0072`** (`0.012`) | `0.014` (`0.683`) |
| *Large only (`h` vs. `k`, all $\mu$): `circularity`* | `5 / 16` | `0.601` vs. `0.286` | **`0.032`** (`0.825`) | `-0.175 ± 0.084` | `0.051` (`0.137`) | `0.075` (`0.775`) |
| *Large only (`h` vs. `k`, all $\mu$): `solidity`* | `5 / 16` | `0.921` vs. `0.845` | **`0.050`** (`0.800`) | `-0.079 ± 0.049` | `0.126` (`0.147`) | `0.109` (`0.750`) |
| *Large only (`h` vs. `k`, all $\mu$): `convexity`* | `5 / 16` | `0.852` vs. `0.674` | **`0.040`** (`0.812`) | `-0.116 ± 0.058` | `0.062` (`0.062`) | **`0.025`** (`0.838`) |

3. **Size confounding, solidity behaviour, and regression sensitivity:**
   - Within small mature penumbrae ($\mu \ge 0.5$), `s` spots in our sample happen to be **twice as large** as `a` spots (`98.5` vs. `48.1 MSH`, $p = 0.024$). Because larger spots typically have lower `circularity` and `convexity`, that size imbalance masks the unadjusted `s` vs. `a` gap ($p = 0.15\text{–}0.17$); controlling for spot area and $\mu$ recovers the asymmetry penalty across all three indices ($p = 0.005\text{–}0.007$). Conversely, in large spots (`h` vs. `k`, area-matched at `350` vs. `339 MSH`), the raw medians separate strongly (`circularity` `0.601` vs. `0.286`, AUC `0.825`), while parametric precision is limited by the natural rarity of `h` spots ($N = 5$).
   - **Solidity within mature penumbrae:** Within this mature-penumbra sample and linear regression specification ($\mu \ge 0.5$, $N = 78$), `solidity` appears less sensitive to spot size ($\beta_A = -0.018 \pm 0.017$ HC3 SE, $p = 0.29$) than `circularity` ($\beta_A = -0.187 \pm 0.036$, $p < 10^{-5}$) or `convexity` ($\beta_A = -0.132 \pm 0.024$, $p < 10^{-5}$)—making it the least size-confounded of the three indices across mature penumbrae (whereas across the full pore-to-spot range in [Case Study 6](spot-scaling.md), all three metrics decline with area).
   - **Bounded-outcome and specification sensitivity ($\mu \ge 0.5$, $N = 78$):** Because shape indices are bounded near `1` and skewed, we verified the primary asymmetry shifts under four alternative specifications—all give closely consistent results:
     - **`circularity`:** 5,000-resample bootstrap 95% CI `[-0.241, -0.078]`; quadratic $(\log_{10} A)^2$ $\Delta_{\mathrm{asym}} = -0.154$ (HC3 $p = 4.2 \times 10^{-4}$); rank-transformed OLS ANCOVA $p = 2.4 \times 10^{-3}$.
     - **`solidity`:** bootstrap 95% CI `[-0.102, -0.029]`; quadratic $\Delta_{\mathrm{asym}} = -0.063$ (HC3 $p = 1.5 \times 10^{-3}$); rank-OLS $p = 1.7 \times 10^{-3}$.
     - **`convexity`:** bootstrap 95% CI `[-0.134, -0.044]`; quadratic $\Delta_{\mathrm{asym}} = -0.089$ (HC3 $p = 3.5 \times 10^{-4}$); rank-OLS $p = 1.7 \times 10^{-3}$.

## Monotonic degradation across Mount Wilson / Hale magnetic complexity

In [Case Study 7](cross-catalog.md), SSC’s photospheric PIL length and near-PIL magnetic flux increased monotonically across NOAA’s Mount Wilson / Hale magnetic classes ($\alpha \rightarrow \beta \rightarrow \beta\gamma \rightarrow \delta$). Here we test whether **purely white-light morphology** of the dominant sunspot shows the complementary geometric progression—from compact, round spots in simple $\alpha$ and $\beta$ regions to deeply indented, multi-umbrae penumbrae in complex $\beta\gamma$ and $\delta$ configurations.

![Solidity versus dominant whole-spot area comparing symmetric and asymmetric McIntosh classes, alongside median circularity, solidity, and convexity across NOAA Hale magnetic classes Alpha, Beta, Beta-Gamma, and Delta.](../assets/morphology-area-and-hale.svg)

*Figure 2. (a) Dominant-spot `solidity` versus `area_msh` for symmetric (`s, h`, blue circles) and asymmetric (`a, k`, orange triangles) penumbrae ($\mu \ge 0.5$, $N = 78$), with parallel area-and-$\mu$-adjusted OLS trend lines evaluated at median $\mu$ and the McIntosh $2.5^\circ$ diameter scale (`~250 MSH`, dotted vertical line). (b) Median and interquartile range of `circularity`, `solidity`, and `convexity` across independent NOAA/SWPC Hale magnetic classes ($\mu \ge 0.5$, $N = 106$).*

| SSC morphology metric ($\mu \ge 0.5$) | $\alpha$ ($N = 28$) | $\beta$ ($N = 61$) | $\beta\gamma$ ($N = 12$) | $\delta$-class ($N = 5$) | Kruskal–Wallis $H$ ($p$) | Simple ($\alpha,\beta$) vs. Complex ($\beta\gamma,\delta$) $p$ |
| --- | --- | --- | --- | --- | --- | ---: |
| `circularity` | `0.741` `[0.621, 0.804]` | `0.720` `[0.612, 0.831]` | `0.366` `[0.283, 0.744]` | **`0.159`** `[0.145, 0.190]` | `21.9` ($6.8 \times 10^{-5}$) | $1.6 \times 10^{-5}$ |
| `solidity` | `0.918` `[0.879, 0.940]` | `0.913` `[0.864, 0.930]` | `0.860` `[0.780, 0.912]` | **`0.688`** `[0.596, 0.711]` | `18.1` ($4.1 \times 10^{-4}$) | $3.5 \times 10^{-4}$ |
| `convexity` | `0.925` `[0.879, 0.968]` | `0.934` `[0.855, 1.000]` | `0.700` `[0.652, 0.943]` | **`0.549`** `[0.542, 0.602]` | `21.2` ($9.5 \times 10^{-5}$) | $2.3 \times 10^{-5}$ |
| *Reference: `area_msh`* | `81.0` | `23.1` | `168.6` | `359.2` | `17.9` ($4.6 \times 10^{-4}$) | $5.8 \times 10^{-5}$ |

All three morphology parameters drop sharply between simple ($\alpha, \beta$) and complex ($\beta\gamma, \delta$) active regions ($p = 1.6 \times 10^{-5}$ to $3.5 \times 10^{-4}$; across all $\mu$, $N = 143$: $p = 6.4 \times 10^{-7}$ to $3.7 \times 10^{-5}$), with $\delta$-class spots dropping to median **`circularity = 0.159`**, **`solidity = 0.688`**, and **`convexity = 0.549`**.

**Area-and-$\mu$ sensitivity check on Hale complexity ($\mu \ge 0.5$, $N = 106$):** Because complex $\beta\gamma$ and $\delta$ spots are also substantially larger (`169–359 MSH` vs. `23–81 MSH`), we tested whether the complex-versus-simple drop persists after controlling for $\log_{10}(\text{area\_msh})$ and $\mu$. It remains strongly significant across all three metrics: **`circularity` $\Delta_{\mathrm{complex}} = -0.206 \pm 0.064$** (HC3 $p = 1.8 \times 10^{-3}$, OLS $p = 3.0 \times 10^{-5}$), **`solidity` $\Delta_{\mathrm{complex}} = -0.107 \pm 0.034$** (HC3 $p = 1.9 \times 10^{-3}$, OLS $p = 6.9 \times 10^{-7}$), and **`convexity` $\Delta_{\mathrm{complex}} = -0.121 \pm 0.039$** (HC3 $p = 2.5 \times 10^{-3}$, OLS $p = 7.8 \times 10^{-6}$).

## Spherical limb-tangent alignment and sign-inversion control for `orientation_deg`

While [Case Study 6](spot-scaling.md) verified that SSC’s image-plane `eccentricity` tracks the spherical projection floor $e(\mu) = \sqrt{1 - \mu^2}$, `eccentricity` alone does not test the **axis direction** or **sign convention** of the best-fit ellipse. Spherical foreshortening provides a direct, parameter-free geometric check of `orientation_deg`:

1. Near disc centre ($\mu \rightarrow 1$), projection is nearly isotropic, so the major-axis offset relative to the local limb tangent should approach a uniform distribution on $[0^\circ, 90^\circ]$ (expected median `45.0°`, expected fraction within $20^\circ$ equal to `22.2%`, axial alignment index $\langle\cos 2\Delta\phi_{\mathrm{tan}}\rangle \approx 0$).
2. Toward the solar limb ($\mu \rightarrow 0$), foreshortening compresses every spot radially by a factor $\mu$ while leaving its tangential width unchanged. Therefore the image-plane major axis (`orientation_deg`, measured counter-clockwise from `+x` towards `+y` modulo $180^\circ$) must align with the **local limb tangent**:
   $$\phi_{\mathrm{tan}} = (\theta_{\mathrm{deg}} + 90^\circ) \bmod 180^\circ, \qquad \Delta\phi_{\mathrm{tan}} = \min\!\Big(\lvert\phi - \phi_{\mathrm{tan}}\rvert \bmod 180^\circ,\; 180^\circ - \lvert\phi - \phi_{\mathrm{tan}}\rvert \bmod 180^\circ\Big) \in [0^\circ, 90^\circ]$$
3. **Intentional sign-inversion fault-injection control:** Injecting an artificial sign flip (`180° − orientation_deg`, mimicking a reversed image row axis or clockwise angle convention) must visibly break the limb-tangent alignment at mid-latitude active belts.

![Major-axis offset from the exact solar limb tangent versus viewing cosine mu, and near-limb versus disc-centre alignment histograms with sign-flip control across N = 386 spots >= 5 MSH.](../assets/morphology-limb-orientation.svg)

*Figure 3. (a) Angular offset $\Delta\phi_{\mathrm{tan}}$ between SSC `orientation_deg` and the local limb tangent $(\theta_{\mathrm{deg}} + 90^\circ) \bmod 180^\circ$ versus viewing cosine $\mu$ for all whole spots $\ge 5\,\mathrm{MSH}$ ($N = 386$), with binned medians and interquartile ranges (orange) and the isotropic $45^\circ$ expectation (dashed grey). (b) Distribution of $\Delta\phi_{\mathrm{tan}}$ near the limb ($\mu < 0.5$, orange), near disc centre ($\mu \ge 0.85$, blue), and under the intentional sign-inversion control `180° − orientation_deg` at the limb (black dotted histogram).*

| Sample & $\mu$ bin | $N$ | Median $\Delta\phi_{\mathrm{tan}}$ [IQR] | Fraction $< 20^\circ$ | $\langle\cos 2\Delta\phi_{\mathrm{tan}}\rangle$ | Sign-flip control median | KS test vs. Uniform$[0^\circ, 90^\circ]$ $p$ |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| **Spots $\ge 5\,\mathrm{MSH}$ ($N = 386$; $\rho = +0.473$, $p = 6.0 \times 10^{-23}$)** | | | | | | |
| Near limb ($\mu < 0.5$) | `66` | **`4.6°`** `[2.4°, 9.4°]` | **`90.9%`** | **`+0.887`** | `32.0°` | $1.3 \times 10^{-34}$ |
| Mid-outer ($0.5 \le \mu < 0.7$) | `68` | `19.6°` `[9.7°, 40.3°]` | `50.0%` | `+0.516` | `44.2°` | $1.8 \times 10^{-8}$ |
| Mid-inner ($0.7 \le \mu < 0.85$) | `75` | `19.2°` `[9.0°, 44.1°]` | `50.7%` | `+0.428` | `43.3°` | $3.1 \times 10^{-6}$ |
| Disc centre ($\mu \ge 0.85$) | `177` | **`40.7°`** `[22.7°, 65.3°]` | **`24.3%`** | `+0.051` | `47.1°` | `0.38` *(isotropic)* |
| **Mature spots $\ge 20\,\mathrm{MSH}$ ($N = 189$; $\rho = +0.488$, $p = 1.1 \times 10^{-12}$)** | | | | | | |
| Near limb ($\mu < 0.5$) | `38` | **`3.9°`** `[1.6°, 7.4°]` | **`92.1%`** | **`+0.924`** | `32.2°` | $2.0 \times 10^{-22}$ |
| Disc centre ($\mu \ge 0.85$) | `78` | `38.5°` `[18.1°, 61.9°]` | `28.2%` | `+0.148` | `49.4°` | `0.028` |

- **Limb-tangent collapse on both solar limbs:** Near the limb ($\mu < 0.5$), `orientation_deg` aligns with the local spherical limb tangent to a median offset of **`4.6°`** (**`90.9%`** within $20^\circ$, $\langle\cos 2\Delta\phi_{\mathrm{tan}}\rangle = +0.887$; **`3.9°`** and **`92.1%`** for mature spots $\ge 20\,\mathrm{MSH}$). Splitting by hemisphere confirms symmetric behaviour on **both** limbs: **East limb** ($\text{lcm} < 0$, $N = 52$): median `5.1°`, `90.4% < 20°`, $\langle\cos 2\Delta\phi_{\mathrm{tan}}\rangle = +0.871$; **West limb** ($\text{lcm} > 0$, $N = 14$): median `2.3°`, `92.9% < 20°`, $\langle\cos 2\Delta\phi_{\mathrm{tan}}\rangle = +0.945$.
- **Disc-centre isotropy & eccentricity sensitivity:** Near disc centre ($\mu \ge 0.85$), $\Delta\phi_{\mathrm{tan}}$ relaxes to an approximately uniform distribution (`40.7°`, `24.3% < 20°`, $\langle\cos 2\Delta\phi_{\mathrm{tan}}\rangle = +0.051$, KS $p = 0.38$). Restricting to intrinsically elongated disc-centre spots (`eccentricity >= 0.5`, $N = 148$) gives `median = 39.3°`, `25.7% < 20°`, and $\langle\cos 2\Delta\phi_{\mathrm{tan}}\rangle = +0.098$, confirming that disc-centre isotropy is not an artefact of noisy angles on near-circular masks. Including all `1,174` spots with defined `orientation_deg` still yields $\rho = +0.341$ ($p = 2.6 \times 10^{-33}$, near-limb median `7.6°`).
- **Sign-inversion fault-injection control:** Reflecting `orientation_deg → 180° − orientation_deg` degrades the near-limb median offset from **`4.6°`** to **`32.0°`** (dropping $\rho$ from `+0.473` to `+0.149`), confirming the counter-clockwise `+x → +y` handedness. The reflected median remains slightly below `45°` only because solar active latitudes cluster around $\lvert\text{lat}\rvert \approx 10^\circ\text{–}25^\circ$, where East/West limb tangents lie near $90^\circ$ (vertical) and are partially invariant under vertical reflection.
- **Expected `NaN` behaviour on isotropic masks:** Across all `1,202` whole spots, `28` (`2.3%`) have `orientation_deg = NaN`—every one is a tiny isotropic pore (`n_pixels <= 21`), matching SSC’s documented definition.

## Limitations, caveats, and scope

1. **Modest sample sizes for naturally rare classes (`h` and $\delta$):** Even across a uniform 15.5-year archive (`143` unique NOAA active regions), large symmetric spots (`h`: $N = 5$ all $\mu$, $N = 3$ at $\mu \ge 0.5$) and $\delta$-class regions ($N = 6$ all $\mu$, $N = 5$ at $\mu \ge 0.5$) are inherently rare on the Sun. Their directional separation from `k` and $\alpha/\beta$ is large (`AUC = 0.80–0.83`), but fine parametric estimates within `h` vs. `k` remain sample-limited.
2. **Operational NOAA SRS timing offset and human classification scatter:** NOAA/SWPC SRS tables are issued once daily (`00:30 UT`) from ground-based SOON observations, whereas SSC analyses a single `12:00 TAI` SDO/HMI snapshot—an inherent `~12 hr` evolution window—and manual McIntosh classifications carry documented inter-observer differences ([Janssens et al. 2025](https://doi.org/10.1051/swsc/2025007)). The observed `0.72–0.76` residual ROC-AUC therefore represents a conservative lower bound on the underlying morphological separation.
3. **Pixel-digitisation ceiling on `circularity` for tiny pores:** Because SSC computes `circularity = 4πN / P²` from the four-direction Crofton perimeter on a discrete pixel grid, tiny compact pores can exceed `1.0` (observed on `284 / 1,202` whole spots with median size `7 px` / `0.36 MSH`, max `1.199`; only `1 / 106` matched dominant spots—NOAA `12847`, `p = x`, `3.6 MSH`, `1.031`—and `0` mature penumbral spots), matching the documented caveat in the [Data dictionary](../DATA_DICTIONARY.md).
4. **What this sanity check does *not* establish:** Reproducing McIntosh penumbral symmetry, Hale complexity ordering, and spherical limb-tangent alignment confirms that `circularity`, `solidity`, `convexity`, and `orientation_deg` behave consistently with established visual morphology and projection geometry. It does **not** establish solar flare forecasting skill, replace multi-wavelength magnetic complexity metrics, or validate filament-scale penumbral shapes.

[Download the 53-slot whole-spot table (CSV)](../assets/morphology-spots-stride4.csv) · [Download the 143-region matched NOAA SRS table (CSV)](../assets/morphology-matched-groups.csv) · [Download the full statistical results (JSON)](../assets/morphology-results.json) · [Download the reproducible analysis script (Python)](../assets/morphology-analysis.py)

**References.**
- P. S. McIntosh (1990), [The classification of sunspot groups](https://doi.org/10.1007/BF00158405), *Solar Physics* 125, 251–267.
- P. L. Bornmann & D. Shaw (1994), [Flare rates and the McIntosh active-region classifications](https://doi.org/10.1007/BF00712882), *Solar Physics* 150, 127–146.
- A. E. McCloskey, P. T. Gallagher, & D. S. Bloomfield (2016), [Flaring rates and the evolution of sunspot group McIntosh classifications](https://doi.org/10.1007/s11207-016-0933-y), *Solar Physics* 291, 1711–1738.
- J. Janssens, V. Delouille, F. Clette, & J. Andries (2025), [Solar flare rates and probabilities based on the McIntosh classification: Impacts of GOES/XRS rescaling and revisited sunspot classifications](https://doi.org/10.1051/swsc/2025007), *J. Space Weather Space Clim.* 15, 14.

Observations courtesy of NASA/SDO and the HMI science team; daily active-region classifications courtesy of NOAA/SWPC Solar Region Summaries.

[All case studies](index.md) · [← Cross-catalogue comparison: Debrecen, NOAA/SWPC, and WDC-SILSO](cross-catalog.md) · [Next → Scientific methods](../science/index.md)
