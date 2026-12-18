# Optional magnetic structure and potential fields

**Experimental.** All photospheric magnetic diagnostics and modelled fields are subject to the limitations in the [known limitations](KNOWN_ISSUES.md#scientific-validation).

This research preview estimates a local current-free field from the radial approximation to HMI line-of-sight data. Every elevated field value is a model prediction. Geometric heights do not identify particular emission layers. Fixed footprints do not follow field lines.

## What the model predicts

SSC uses an experimental current-free field above a plane. Writing **B = −∇ψ** and requiring zero divergence gives **∇²ψ = 0**. Each non-uniform horizontal Fourier mode of the vertical field decreases with height h by **exp(−|k|h)**. Shorter spatial scales therefore decay faster. The retained uniform vertical mode makes the result sensitive to net flux in the padded domain.

The boundary comes from the [estimated radial field](science/index.md#from-the-los-magnetogram-to-flux). Horizontal components and height profiles are model predictions. The [worked HMI example](gallery/modelling.md) shows how to keep domain warnings with the profile. A potential field cannot measure electric currents or free magnetic energy.

## Try it without a network or credentials

```python
import ssc

catalog = ssc.example(
    "field-example",
    formats=("csv", "sqlite", "html"),
    extrapolation=True,
)
print(catalog.atmospheric_table("magnetic_structure"))
print(catalog.atmospheric_table("potential_field"))
print(catalog.atmospheric_table("decay_index"))
```

The [example report](../examples/reference/report.html) uses synthetic inputs with a small field of view. Inspect the context warnings. The [2 Mm map](../examples/reference/field-2Mm.png) shows the estimated vertical component on the local grid.

## Configure a streamed run

```python
model = ssc.PotentialField(
    heights_mm=[0, 1, 2, 5, 10, 20, 30, 50],
    targets=["region", "whole_spot", "umbra", "penumbra_only"],
    columns=["mean_bz", "mean_bh", "unsigned_flux_mx", "potential_energy_erg"],
    device="cpu",
    save_cube=False,
)
catalog = ssc.run(
    "2023-07-01 11:59:23",
    local=True,
    data_dir="hmi",
    out_dir="field-study",
    formats=("csv", "sqlite", "html"),
    columns="basic",
    extrapolation=model,
)
```

Real runs need the normal input files and trained model. The CLI flag `--extrapolation` uses defaults. Omit it to skip the field calculation. Use the Python API for custom heights. SSC inserts height zero when necessary. Heights must increase strictly. The default grid samples 0, 0.5, 1, 2, 5, 10, 20, 30, 50, 75 and 100 Mm. Here `_mm` denotes **megametres**. The default targets are the region, whole spots and individual umbrae. The independent solver device setting accepts `auto`, `cpu` or `cuda`. PyTorch is optional for CPU post-processing.

### Revisit a catalogue

```python
region = ssc.open_catalog("field-example").select(noaa=19999)
profiles = region.extrapolate(
    heights_mm=[1, 2, 5, 10, 20],
    columns="all",
    device="cpu",
    out_dir="new-profiles",
)
print(profiles.measure())
profiles.plot(height_mm=2, component="bz").savefig("vertical.png")
profiles.plot_profile("mean_bh").savefig("horizontal.png")
profiles.plot_decay_index().savefig("decay.png")
```

Stored atmospheric tables can be read and selected without raw images. Recomputing and plotting field layers require the original magnetograms and saved labels. Post-processing accepts eager catalogues too. It holds summary rows for the whole selection in memory. Select one region or interval for large studies. For many observations, use the default streamed run and `formats`. Set `save_cube=True` only when needed. It stores compressed, ordered NPZ layers with bx, by, bz in G, height, pixel spacing, centre latitude and longitude, boundary validity and region footprint. A post-processing cube requires a fresh output directory. `plot` takes a zero-based group index and any of bx, by, bz, bh or b. Use `plot_profile(..., feature="umbra", spot_id=1)` for a specific local ID. Identities are local to each exposure.

## Data products

Time is UTC. Each record includes NOAA and HARP identifiers, solver device and warnings. Exported CSV, SQLite and optional Parquet use the same three names. The HTML preview shows the first available model profile and limited table samples. The private index stores model rows by HARP. They are separate from the 13-column default catalogue. The run's `include_regions` switch controls the ordinary region summary. The `targets` option controls the model footprints.

### magnetic_structure

Calculated over the whole rectangular HARP footprint on the remapped photospheric grid, including quiet pixels. The polarity inversion line (PIL) is the zero contour after Gaussian smoothing with σ = 1 Mm. Its length is the sum of contour segment lengths. Strong segments have a smoothed horizontal gradient magnitude of at least 50 G/Mm. The near-PIL measurement sums unsigned radial flux within 15 Mm of rasterised strong segments in the footprint. These are operational definitions, not the Schrijver R parameter. The PIL search includes weak-field zero crossings. Inspect noise sensitivity before interpreting lengths.

The bipolar axis connects opposite polarity centres weighted by absolute field. Separation is in Mm and tilt is the undirected angle from local west towards north in [−90°, 90°). Unipolar regions have no separation or tilt. Flux imbalance is signed divided by unsigned flux. The mean absolute horizontal gradient of the unsmoothed vertical component is in G/Mm. The table includes the grid centre in Stonyhurst degrees, resolution, fractions of usable grid samples inside the region and across the entire domain, and the full-domain imbalance.

### potential_field

Each region has spot ID zero. Other IDs match the original label map. Sampling uses vertical columns above each remapped mask. The photospheric reference in this table is the remapped boundary. Its area and flux may differ from the native spherical pixel measurements. Never sum the region, whole spots and their nested components.

| Fields | Definition |
|---|---|
| mean_bz, mean_abs_bz, mean_bh, mean_b | Mean vertical, absolute vertical, horizontal magnitude and total magnitude in G |
| max_b, std_b | Maximum and population standard deviation of total field magnitude in G |
| positive_flux_mx, negative_flux_mx, signed_flux_mx, unsigned_flux_mx | Vertical flux through the selected horizontal footprint in Mx. The negative contribution retains its sign. |
| flux_imbalance, polarity_separation_mm, mean_gradient_g_mm | Same definitions as on the photospheric grid, applied to each layer |
| inclination_deg | Mean acute angle to the local vertical, excluding zero vectors |
| energy_density, magnetic_pressure | Mean B²/(8π) in erg/cm³ or dyn/cm² in Gaussian cgs |
| potential_energy_erg | Cumulative potential energy in the sampled vertical column, trapezoidal integration from zero to each height. Check convergence with denser sampling. |

The basic preset selects mean_bz, mean_bh, mean_b, unsigned_flux_mx and energy_density. Choose `columns="all"` on the model for every metric, or specify a list. Energy here cannot estimate free energy or magnetic currents.

### decay_index

The solver samples the mean horizontal field over pixels nearest the midpoints of the photospheric PIL segments. The index is −d ln(mean Bh)/d ln(height). It uses three-point derivatives on the requested log-height grid, with one-sided endpoints. At least three consecutive positive heights with field above 10⁻¹⁰ G are required. The index at zero is undefined. Missing samples interrupt the derivative. The columns h10_mm, h15_mm and h20_mm repeat the first upward crossings of 1.0, 1.5 and 2.0, linearly interpolated in log height. Missing crossings are blank. These are model diagnostics. A fixed threshold cannot diagnose an eruption. For scientific context see [Baumgartner, Thalmann and Veronig](https://arxiv.org/abs/1712.05106).

## Numerical conventions and limitations

- The local west–north orthographic grid uses 0.5 Mm pixels. The calculation uses the surrounding magnetogram, including both polarities outside spots, and requests a margin up to 100 Mm on each side. Nearest-neighbour labels preserve IDs. The field is bilinearly interpolated. In streaming regional mode the line-of-sight field is interpolated before radial conversion. Reopened prepared maps use the reverse order. Small interpolation differences are possible.
- The boundary is zero padded to at least twice each dimension. For horizontal wavevector k, the FFT solution multiplies Bz by exp(−|k|h). The horizontal multipliers are −i kx/|k| and −i ky/|k|. The uniform vertical mode of the padded domain is retained. Self-conjugate Nyquist derivative terms vanish. The resulting periodic solution can be sensitive to the margin, net flux and exterior field. The uniform mode persists aloft. Only finite-height energy is reported.
- Directions with projection cosine ≤0.2 and missing data are excluded. Invalid boundary pixels are filled with zero for the FFT. A footprint under 99% coverage is withheld. `incomplete_boundary`, `partial_context`, `model_withheld` and `unresolved_footprint` distinguish missing inputs and masks too small to resolve.
- `limited_context` means the height exceeds the smallest available surrounding margin. `crossing_limited` means at least one crossing exceeds that margin or the curvature limit. `curvature` starts at 0.1 solar radii and `wide_planar_domain` flags a domain over 300 Mm. `flux_imbalance` flags absolute domain imbalance above 0.1. `no_pil` and `undefined_index` identify undefined diagnostics. Overlapping HARPs remain separate.
- These thresholds are screening choices. Check sensitivity to spatial domain, projection, PIL definition and height spacing before publication. Analytic tests check individual Fourier modes, the uniform mode, recovery of the lower boundary, divergence and curl, PIL length and decay-index crossings. The real HMI check exercises one region. It supplies no independent atmospheric ground truth.
