# Known issues

Review what has been verified numerically, what remains experimental or pending independent validation, and known upstream data and service limitations before publishing results based on SSC.

## Issues overview

| Topic | Category | Summary |
| --- | --- | --- |
| [**1. Readiness and general limitations**](../KNOWN_ISSUES.md) | Scope and caveats | Readiness matrix, checkpoint provenance, validation gaps, preprocessing sensitivity, geometry/flux conventions, and untested regimes. |
| [**2. Dark-umbra U-Net dropout**](dark-umbra-dropout.md) | Segmentation | Why the unmodified U-Net drops dark umbral cores, SSC's `soft_25_35` mitigation, and standalone-weight caveats. |
| [**3. Limitations of magnetic field extrapolation**](magnetic-extrapolation.md) | Experimental model | Current-free planar FFT assumptions, viewing-angle selection criteria, and why LOS extrapolations cannot recover shear or free energy. |
| [**4. Early-mission HMI HARP header rotation mismatch**](mharp-header-rotation.md) | Upstream JSOC data | Intermittent `+0.06909°` `CROTA2`/`CRVAL` mismatch in 2010–2012 `hmi.Mharp_720s` headers and why affected slots are marked `failed`. |
| [**5. JSOC bulk export limits and polling reliability**](jsoc-export-limits.md) | Upstream service | `status=7` pending-export cap (down to 1), per-series retry trap, transient download drops, and `drms` polling retries in SSC `0.4.1`. |

For recorded test outcomes and numerical parameter evidence, see [**Verification**](../verification/index.md).
