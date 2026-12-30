# 11. Magnetic field extrapolation: Critical height and polarity separation

> **Dataset:** 28 bipolar NOAA active regions (2012–2024) · 28 SDO/HMI magnetograms · Potential-field modelling (`ssc 0.3.1.dev1`)
>
> **SSC parameters evaluated:** `polarity_separation_mm`, `pil_length_mm`, `pil_mean_bh`, `decay_index`, `h15_mm` (equivalent crossing checks for `h10_mm` and `h20_mm` are numerical).
>
> **Status:** SSC potential-field extrapolations and decay-index critical heights are **experimental** (see [3. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md)).

Solar eruptions often begin when a twisted magnetic structure rises into a layer of the corona where the overlying magnetic field weakens too rapidly to hold it down. In a simple bipolar active region, magnetic field models predict that the critical height is approximately half the distance between the positive and negative magnetic polarities.

We tested whether SSC’s built-in potential-field diagnostics (`polarity_separation_mm`, `decay_index`, and `h15_mm` in `ssc 0.3.1.dev1`) reproduce the empirical relationship reported by [Wang et al. (2017)](https://doi.org/10.3847/2041-8213/aa7898) and [James et al. (2022](https://doi.org/10.1051/0004-6361/202243652), [2024)](https://arxiv.org/abs/2409.02695) across 28 simple bipolar active regions. One megametre (Mm) equals 1,000 km.

Read [3. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md) before interpreting these results. This comparison checks SSC’s extrapolation against published potential-field studies; it is not an independent observational test of the real coronal magnetic field.

## How high before the overlying field gives way?

As you move upward above an active region, the horizontal magnetic field $B_h(h)$ that arches between its opposite polarities gets weaker. The **magnetic decay index** measures how steeply that field falls off with height $h$:

$$
n(h) = -\frac{\mathrm{d}\ln B_h(h)}{\mathrm{d}\ln h}.
$$

In the ideal torus-instability model, an embedded magnetic flux rope becomes unstable to runaway expansion once it reaches the height where $n(h)$ crosses **$1.5$**.

In the notation below, $d$ is the polarity separation and the critical height is the height at which the decay index reaches 1.5. Three published SDO/HMI potential-field studies measured how that critical height scales with the separation $d$ between opposite magnetic polarities:

- **Wang et al. (2017)** studied 60 M- and X-class flaring regions and found a linear slope of **0.54** overall, matching the rule of thumb $h_{\mathrm{crit}} \simeq d / 2$.
- **James et al. (2022)** followed 42 active regions across the solar disc and fitted **$h_c = (0.52 \pm 0.04)\,d + (4.55 \pm 2.27)\,\mathrm{Mm}$** for 34 bipolar regions.
- **James et al. (2024)** extended the analysis to 21,584 daily HMI and MDI magnetograms and reported **$h_c = 0.50\,d + 7.35\,\mathrm{Mm}$** (Pearson correlation $r = 0.854$).

## Testing SSC on 28 bipolar active regions

Before running any extrapolations, we selected **28 independent, simple bipolar (`BETA`) NOAA active regions** from 2012–2015 and 2021–2024 (excluding NOAA 13354). Every region sat within $30^\circ$ of disc centre, had clean HMI quality flags, and occupied its own HARP patch; together, the sample spans a broad range of sizes from compact ($d = 14.9\,\mathrm{Mm}$) to wide ($d = 132.9\,\mathrm{Mm}$). Four further candidates were excluded during photospheric screening (before any modelling) because they exceeded $30^\circ$, were strongly flux-imbalanced, or lacked a clear bipolar layout.

For each region, we ran SSC’s planar FFT potential-field extrapolation directly on a 2 Mm height grid (`0, 1, 2, 4, …, 120 Mm`) and read `polarity_separation_mm`, `decay_index`, and `h15_mm` straight from SSC’s `magnetic_structure` and `decay_index` tables:

```python
cfg = ssc.PotentialField(
    heights_mm=[0, 1, *range(2, 122, 2)],
    targets=("region",),
    device="cpu",
)
```

In `ssc 0.3.1.dev1`, SSC identifies active magnetic flux where the mesoscale smoothed radial field ($\sigma = 5\,\mathrm{Mm}$) reaches $|B_{\mathrm{smooth}}| \ge 100\,\mathrm{G}$, uses that active mask for photospheric polarity centroids ($d$), traces the active polarity inversion line (PIL) inside the convex hull of the opposite polarities, and computes $n(h)$ and `h15_mm` from the PIL-averaged horizontal field $\overline{B}_h(h)$.

## Critical height tracks polarity separation

All 28 regions produced an SSC `h15_mm` crossing. The sample follows the published trend on average, with appreciable region-to-region scatter.

![Native SSC critical heights across 28 bipolar active regions compared with the published linear relations of James et al. (2022) and James et al. (2024).](../assets/critical-height-separation.svg)

*Figure 1. Blue points show native SSC (`0.3.1.dev1`) measurements of `h15_mm` versus `polarity_separation_mm` for all 28 active regions. Filled circles lie within SSC’s planar curvature warning limit ($0.1\,R_\odot \approx 69.6\,\mathrm{Mm}$, $n = 25$); open circles mark the three regions at or above it (`NOAA 13134`, `NOAA 13479`, and wide `NOAA 13282` at `70.1 Mm`). The orange line and shaded band show the least-squares fit and 95% confidence band across all 28 regions.*

Across all 28 active regions, SSC’s least-squares fit is **$h_{1.5} = (0.54 \pm 0.07)\,d + (4.4 \pm 4.9)\,\mathrm{Mm}$** (Pearson correlation $r = 0.82$, median $h_{1.5} / d = 0.58$; robust least-absolute-deviation fit $0.48\,d + 5.8\,\mathrm{Mm}$). The fitted relation is close to James et al. (2022)’s bipolar relation (`0.52 d + 4.55`) and James et al. (2024)’s solar-cycle relation (`0.50 d + 7.35`) with mean offsets of **+1.0 Mm** and **−0.6 Mm** (root-mean-square deviation **11.4 Mm** against both). The shaded band describes uncertainty in the fitted mean, not the expected range of individual active regions.

Two weak, diffuse regions (`NOAA 13134` at `83.1 Mm` and `NOAA 13479` at `96.9 Mm`) sit well above the line and above SSC’s `69.6 Mm` planar curvature limit; their behaviour resembles the elevated critical heights James et al. (2024) noted in near-quiet-Sun regions, but SSC's planar approximation is less reliable at these heights. Among the 25 regions below `69.6 Mm`, the Pearson correlation tightens to **$r = 0.89$**.

## Watching the decay index rise with height

To see why wider sunspot pairs reach instability higher in the corona, Figures 2 and 3 follow three well-balanced bipolar active regions spanning a fourfold range in polarity separation: `NOAA 12823` ($d = 33.4\,\mathrm{Mm}$), `NOAA 13464` ($d = 58.5\,\mathrm{Mm}$), and `NOAA 13282` ($d = 132.9\,\mathrm{Mm}$).

![Native SSC decay-index profiles for NOAA 12823, NOAA 13464, and NOAA 13282 cross n = 1.5 at 20.2, 35.5, and 70.1 Mm respectively.](../assets/critical-height-decay-profiles.svg)

*Figure 2. Native SSC `decay_index` profiles $n(h)$ along the active PIL for three representative active regions. Wider polarity separations keep the overlying loops stronger to greater heights, pushing `h15_mm` from 20.2 Mm to 35.5 Mm and 70.1 Mm.*

![Remapped radial magnetograms for NOAA 12823, NOAA 13464, and NOAA 13282 showing SSC's active-flux convex hull, active PIL, and polarity centroids.](../assets/critical-height-magnetograms.png)

*Figure 3. SSC remapped radial magnetograms for the same three regions. The teal outline shows the convex hull of active flux ($|B_{\mathrm{smooth}}| \ge 100\,\mathrm{G}$), gold points trace SSC’s active PIL inside it, and circles mark SSC’s flux-weighted positive (`+`) and negative (`−`) centroids separated by $d$.*

When opposite magnetic polarities sit close together (`NOAA 12823`), their connecting arches stay low and weaken rapidly with height, crossing $n = 1.5$ at just **20.2 Mm**. Pull the polarities four times further apart (`NOAA 13282`), and the overlying field arches much higher into the corona, delaying `h15_mm` to **70.1 Mm**, right at the edge of SSC’s planar curvature limit.

## What we learn

SSC's potential-field diagnostics recover the expected population-level relationship between critical height and polarity separation in these 28 bipoles. The average relation is useful for comparing samples; a single region can depart substantially from it. An independent check on analytical buried-monopole bipoles also confirms that SSC’s FFT solver recovers exact midpoint critical heights to **better than 1%** (`0.01–0.49 Mm`) and is insensitive to quiet-Sun background noise (`< 0.3 Mm` shift under `10 G` synthetic noise).

**Methodological note.** SSC computes $n(h)$ from the horizontal field averaged along the active PIL ($\overline{B}_h(h)$), whereas James et al. (2022, 2024) find the critical height above each PIL pixel first and then average those heights. Cross-checking both averaging orders on the same central PILs across all 28 regions yields a mean difference of less than `0.1 Mm`, suggesting the two averaging orders are comparable on average for this selected sample; the mean difference alone does not establish agreement for every PIL.

**Scope.** The comparison is between potential-field modelling studies driven by photospheric magnetograms. The comparison supports consistency with published modelling studies; it does not independently prove the accuracy of reconstructed coronal magnetic fields, validity in complex or non-potential active regions, true eruption onset heights, or flare and CME prediction skill.

[Download the 28-region SSC measurements (CSV)](../assets/critical-height-measurements.csv) · [4. Magnetic structure and potential fields](../POTENTIAL.md#data-products-and-model-quality-flags)

**References.**
- D. Wang, R. Liu, Y. Wang, et al. (2017), [Critical Height of the Torus Instability in Two-Ribbon Solar Flares](https://doi.org/10.3847/2041-8213/aa7898), *ApJL* 843, L9.
- A. W. James, D. R. Williams, & J. O’Kane (2022), [Evolution of the critical torus instability height and CME likelihood in solar active regions](https://doi.org/10.1051/0004-6361/202243652), *A&A* 665, A37.
- A. W. James, L. M. Green, G. Barnes, L. van Driel-Gesztelyi, & D. R. Williams (2024), [How does the critical torus instability height vary with the solar cycle?](https://arxiv.org/abs/2409.02695), *arXiv:2409.02695*.

Observations courtesy of NASA/SDO and the HMI science team.

---

[All case studies](index.md) · [← Magnetic complexity and polarity inversion lines](magnetic-complexity.md) · [Next → Magnetic flux, polarity separation, and critical height](flux-scaling.md)
