# 4. Magnetic structure and potential fields

**Experimental.** All photospheric magnetic diagnostics and modelled fields are subject to the limitations in [4. Known limitations](KNOWN_ISSUES.md#scientific-validation).

This research preview estimates a local current-free field from the radial approximation to HMI line-of-sight data. Every elevated field value is a model prediction. Geometric heights do not identify particular emission layers, and fixed footprints do not follow field lines.

## What the model predicts

SSC uses an experimental current-free field above a plane. Writing **B = −∇ψ** and requiring zero divergence gives **∇²ψ = 0**. Each non-uniform horizontal Fourier mode of the vertical field decreases with height *h* by **exp(−|k|h)**. Shorter spatial scales therefore decay faster. The retained uniform vertical mode makes the result sensitive to net flux in the padded domain.

The boundary comes from the [estimated radial field](science/measurements.md#from-the-los-magnetogram-to-flux). Horizontal components and height profiles are model predictions. A potential field cannot measure electric currents or free magnetic energy.

For worked examples and Python usage, see [6. Magnetic field modelling](gallery/modelling.md) and [`ssc.PotentialField`](api/types.md#ssc.PotentialField).

## Data products

Time is UTC. Each record includes NOAA and HARP identifiers, solver device, and quality warnings. Exported CSV, SQLite, and optional Parquet use the three model table names (`magnetic_structure`, `potential_field`, and `decay_index`). See [Optional model tables](DATA_DICTIONARY.md#optional-model-tables) in the Data dictionary for all column definitions and numerical conventions.

## Numerical conventions and limitations

- The local west–north orthographic grid uses 0.5 Mm pixels. The calculation uses the surrounding magnetogram, including both polarities outside spots, and requests a margin up to 100 Mm on each side. Nearest-neighbour labels preserve IDs. The field is bilinearly interpolated. In streaming regional mode the line-of-sight field is interpolated before radial conversion. Reopened prepared maps use the reverse order. Small interpolation differences are possible.
- The boundary is zero padded to at least twice each dimension. For horizontal wavevector k, the FFT solution multiplies Bz by exp(−|k|h). The horizontal multipliers are −i kx/|k| and −i ky/|k|. The uniform vertical mode of the padded domain is retained. Self-conjugate Nyquist derivative terms vanish. The resulting periodic solution can be sensitive to the margin, net flux and exterior field. The uniform mode persists aloft. Only finite-height energy is reported.
- Directions with projection cosine ≤0.2 and missing data are excluded. Invalid boundary pixels are filled with zero for the FFT. A footprint under 99% coverage is withheld. `incomplete_boundary`, `partial_context`, `model_withheld` and `unresolved_footprint` distinguish missing inputs and masks too small to resolve.
- `limited_context` means the height exceeds the smallest available surrounding margin. `crossing_limited` means at least one crossing exceeds that margin or the curvature limit. `curvature` starts at 0.1 solar radii and `wide_planar_domain` flags a domain over 300 Mm. `flux_imbalance` flags absolute domain imbalance above 0.1. `no_pil` and `undefined_index` identify undefined diagnostics. Overlapping HARPs remain separate.
- These thresholds are screening choices. Check sensitivity to spatial domain, projection, PIL definition and height spacing before publication. Analytic tests check individual Fourier modes, the uniform mode, recovery of the lower boundary, divergence and curl, PIL length and decay-index crossings. The real HMI check exercises one region. It supplies no independent atmospheric ground truth.
