# Optional magnetic structure and potential fields

**Experimental.** All photospheric magnetic diagnostics and modelled fields are subject to the limitations in the [known limitations](KNOWN_ISSUES.md#scientific-validation).

This research preview estimates a local current-free field from the radial approximation to HMI line-of-sight data. Every elevated field value is a model prediction. Geometric heights do not identify particular emission layers. Fixed footprints do not follow field lines.

## What the model predicts

SSC uses an experimental current-free field above a plane. Writing **B = −∇ψ** and requiring zero divergence gives **∇²ψ = 0**. Each non-uniform horizontal Fourier mode of the vertical field decreases with height h by **exp(−|k|h)**. Shorter spatial scales therefore decay faster. The retained uniform vertical mode makes the result sensitive to net flux in the padded domain.

The boundary comes from the [estimated radial field](science/measurements.md#from-the-los-magnetogram-to-flux). Horizontal components and height profiles are model predictions. The [worked HMI example](gallery/modelling.md) shows how to keep domain warnings with the profile. A potential field cannot measure electric currents or free magnetic energy.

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

Time is UTC. Each record includes NOAA and HARP identifiers, solver device, and quality warnings. Exported CSV, SQLite, and optional Parquet use the three model table names (`magnetic_structure`, `potential_field`, and `decay_index`). See [Optional model tables](DATA_DICTIONARY.md#optional-model-tables) in the Data dictionary for all column definitions and numerical conventions.

## Numerical conventions and limitations

- The local west–north orthographic grid uses 0.5 Mm pixels. The calculation uses the surrounding magnetogram, including both polarities outside spots, and requests a margin up to 100 Mm on each side. Nearest-neighbour labels preserve IDs. The field is bilinearly interpolated. In streaming regional mode the line-of-sight field is interpolated before radial conversion. Reopened prepared maps use the reverse order. Small interpolation differences are possible.
- The boundary is zero padded to at least twice each dimension. For horizontal wavevector k, the FFT solution multiplies Bz by exp(−|k|h). The horizontal multipliers are −i kx/|k| and −i ky/|k|. The uniform vertical mode of the padded domain is retained. Self-conjugate Nyquist derivative terms vanish. The resulting periodic solution can be sensitive to the margin, net flux and exterior field. The uniform mode persists aloft. Only finite-height energy is reported.
- Directions with projection cosine ≤0.2 and missing data are excluded. Invalid boundary pixels are filled with zero for the FFT. A footprint under 99% coverage is withheld. `incomplete_boundary`, `partial_context`, `model_withheld` and `unresolved_footprint` distinguish missing inputs and masks too small to resolve.
- `limited_context` means the height exceeds the smallest available surrounding margin. `crossing_limited` means at least one crossing exceeds that margin or the curvature limit. `curvature` starts at 0.1 solar radii and `wide_planar_domain` flags a domain over 300 Mm. `flux_imbalance` flags absolute domain imbalance above 0.1. `no_pil` and `undefined_index` identify undefined diagnostics. Overlapping HARPs remain separate.
- These thresholds are screening choices. Check sensitivity to spatial domain, projection, PIL definition and height spacing before publication. Analytic tests check individual Fourier modes, the uniform mode, recovery of the lower boundary, divergence and curl, PIL length and decay-index crossings. The real HMI check exercises one region. It supplies no independent atmospheric ground truth.
