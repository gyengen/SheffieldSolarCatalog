# 4. Magnetic structure and potential fields

**Experimental.** Modelled coronal fields and potential-field diagnostics are experimental; all magnetic products are subject to the caveats in [Known issues](KNOWN_ISSUES.md#geometry-and-magnetic-field-conventions).

This optional research preview estimates a local current-free (potential) magnetic field above an active region from the radial approximation to HMI line-of-sight magnetograms. Every elevated field value is a model prediction. Geometric heights do not correspond to specific spectral emission layers, and fixed footprints do not trace magnetic field lines.

Before selecting observations or interpreting height-dependent diagnostics, read [3. Limitations of magnetic field extrapolation](issues/magnetic-extrapolation.md), including the recommended viewing-angle and magnetic-complexity selection criteria.

## Planar potential-field equations

In a current-free half-space above a plane, writing $\mathbf{B} = -\nabla \psi$ with $\nabla \cdot \mathbf{B} = 0$ yields Laplace's equation $\nabla^2 \psi = 0$. Taking the 2D horizontal Fast Fourier Transform (FFT) of the lower-boundary vertical field $B_z(x, y, 0)$ with horizontal wavevector $\mathbf{k} = (k_x, k_y)$ and $k = |\mathbf{k}|$:

$$
\hat{B}_z(\mathbf{k}, h) = \hat{B}_z(\mathbf{k}, 0)\, e^{-k h}, \qquad
\hat{B}_x(\mathbf{k}, h) = -i\,\frac{k_x}{k}\,\hat{B}_z(\mathbf{k}, h), \qquad
\hat{B}_y(\mathbf{k}, h) = -i\,\frac{k_y}{k}\,\hat{B}_z(\mathbf{k}, h)
$$

Shorter spatial scales decay exponentially faster with height $h$ (in megametres, Mm). The uniform ($k = 0$) vertical mode is retained and persists aloft, making results sensitive to net flux in the padded domain; self-conjugate Nyquist derivative terms are zeroed. A potential field cannot measure electric currents or free magnetic energy.

For a quantitative sanity check against published potential-field studies, see [11. Magnetic field extrapolation: Critical height and polarity separation](gallery/modelling.md), and for configuration options see [`ssc.PotentialField`](api/types.md#ssc.PotentialField).

## Local orthographic grid and boundary conditions

- **Grid & context margin:** SSC remaps the HARP and surrounding magnetogram onto a local west–north orthographic grid with `0.5 Mm` pixels (using the same IAU 2015 nominal solar radius $R_\odot = 695.7\,\text{Mm}$ as photospheric areas and fluxes), requesting up to a `100 Mm` margin on each side (including both polarities outside spots). Mask labels use nearest-neighbour interpolation; magnetic field values use bilinear interpolation. *(In streaming regional mode, $B_{\text{LOS}}$ is interpolated before radial conversion, whereas reopened prepared maps reverse that order; small interpolation differences are possible.)*
- **Zero padding & projection cutoff:** The boundary array is zero-padded to at least twice each dimension before the FFT. Pixels on the back orthographic hemisphere ($z \le 0$), pixels with parallel-ray projection cosine $p \le 0.2$ (see [3. Area, coordinates, and magnetic flux](science/measurements.md#from-the-los-magnetogram-to-flux)), and non-finite pixels are excluded (filled with zero for the FFT). Any footprint with less than 99% usable boundary coverage is withheld.

## PIL diagnostics and decay index

- **Active polarity inversion lines (PILs):** Identified as the zero contour of $B_z(x, y, 0)$ after mesoscale Gaussian smoothing ($\sigma = 5\,\text{Mm}$), restricted to the convex hull of opposite active polarities where $|B_{\text{smooth}}| \ge 100\,\text{G}$ inside the HARP ROI. This excludes quiet-Sun zero-crossings outside the active group; unipolar or quiet patches yield `no_pil`.
- **Active-region photospheric flux and dipole geometry:** Photospheric `polarity_separation_mm`, `tilt_deg`, and active-region fluxes (`active_positive_flux_mx`, `active_negative_flux_mx`, `active_signed_flux_mx`, `active_unsigned_flux_mx`) all use the same $|B_{\text{smooth}}| \ge 100\,\text{G}$ active mask applied to unsmoothed $B_z$ so quiet-Sun network and noise outside the group do not inflate regional flux, while `flux_imbalance` and elevated `potential_field` column fluxes remain evaluated over the full ROI.
- **Fine-scale strong-gradient PILs:** Retain $\sigma = 1\,\text{Mm}$ smoothing with $|\nabla_h B_z| \ge 50\,\text{G/Mm}$, and `near_strong_pil_flux_mx` sums unsigned radial flux within `15 Mm` of rasterised strong segments (an operational metric, not the Schrijver $R$ parameter).
- **Decay index $n(h)$:** Evaluates the mean horizontal field $\overline{B}_h(h)$ along the active photospheric PIL midpoints and computes three-point derivatives on the log-height grid:

$$
n(h) = -\frac{\mathrm{d}\ln \overline{B}_h(h)}{\mathrm{d}\ln h}
$$

Requires at least three consecutive positive heights with $\overline{B}_h > 10^{-10}\,\text{G}$ (undefined at $h = 0$). Critical heights `h10_mm`, `h15_mm`, and `h20_mm` record the first upward crossings of $n = 1.0, 1.5, 2.0$ linearly interpolated in $\ln h$.

## Data products and model quality flags

When `extrapolation` is enabled, SSC writes three model tables (`magnetic_structure`, `potential_field`, and `decay_index`) in CSV, SQLite, and/or Parquet (see [Optional model tables](DATA_DICTIONARY.md#optional-model-tables) for every column definition). Every row records pipe-separated model `quality_flags`:

| Model quality flag | Meaning |
| --- | --- |
| `incomplete_boundary` | Missing or invalid pixels inside the boundary footprint. |
| `partial_context` | One or more pixels in the remapped model boundary (ROI or surrounding context margin) were missing or excluded (e.g. off-disc or $p \le 0.2$). |
| `model_withheld` | Footprint coverage fell below 99%, so modelled values were withheld. |
| `unresolved_footprint` | Target mask was too small to resolve on the `0.5 Mm` orthographic grid. |
| `limited_context` | Requested height $h$ exceeds the smallest available surrounding margin. |
| `crossing_limited` | At least one decay-index critical height exceeds the margin or curvature limit. |
| `curvature` | Height $h \ge 0.1\,R_\odot$ ($\approx 69.6\,\text{Mm}$), where planar geometry breaks down. |
| `wide_planar_domain` | Remapped planar domain spans more than `300 Mm`. |
| `flux_imbalance` | Absolute domain flux imbalance exceeds `0.1`. |
| `overlapping_harp` | HARP shares detected spot pixels with a neighbouring numbered HARP (overlapping HARPs are modelled separately). |
| `no_pil` | No polarity inversion line segments were found on the smoothed photospheric boundary. |
| `undefined_index` | Too few valid positive heights to compute the log-height decay-index derivative. |

These flags are screening thresholds. Test sensitivity to domain margin, projection, PIL definition, and height grid before publication. Analytic unit tests verify Fourier modes, the uniform mode, boundary recovery, divergence/curl, PIL length, and decay-index crossings; the real HMI check exercises one region and provides no independent coronal ground truth.

---

[Methods overview](science/index.md) · [← 3. Area, coordinates, and magnetic flux](science/measurements.md) · [Next: 5. Model provenance and checks →](MODEL_RELEASE.md)
