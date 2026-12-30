# 3. Limitations of magnetic field extrapolation

**Scientific limitation (experimental model).** The potential-field extrapolation provides a computationally efficient reference configuration, not a reconstruction of all magnetic structures or currents.

## Current approach

SSC employs a planar Fourier-based potential-field extrapolation above the solar photosphere, using an estimate of the radial magnetic field derived from SDO/HMI line-of-sight (LOS) magnetograms.

The method is fast, convenient and suitable for large statistical datasets. However, the current-free assumption limits its physical realism, especially in complex active regions.

| Model | Force-free parameter | Physical scope |
| --- | --- | --- |
| Potential field (SSC) | Zero | Current-free reference field |
| Linear force-free field | Constant, potentially nonzero | Restricted current-carrying configurations |
| Nonlinear force-free field (NLFFF) | May vary between field lines | More flexible current-carrying configurations |

SSC implements only the potential-field case. See [Magnetic structure and potential fields](../POTENTIAL.md) for the numerical method and boundary conditions.

## Recommended observation selection

To reduce uncertainties associated with viewing geometry and magnetic complexity, researchers are encouraged to select:

- Sunspots close to the solar disc centre.
- Relatively simple, approximately circular individual sunspots.
- Sunspots with a clearly dominant magnetic polarity.
- Magnetically stable environments without strong interactions with neighbouring opposite-polarity spots, particularly approaching polarities.
- Short observational sequences during which the viewing geometry changes relatively little.

Circular morphology is a useful initial selection criterion, but it does not establish that the magnetic field is simple or current-free. Inspect both the continuum and magnetogram and include sufficient surrounding magnetic context in the extrapolation domain; isolation of the target does not justify omitting distant return flux.

## Limitations of temporal investigations

As an active region traverses the solar disc, the measured LOS field represents a changing projection of the underlying magnetic field vector.

Near disc centre, the LOS measurement primarily represents the radial magnetic field. Towards the limb, horizontal field components increasingly contribute to the measurement. Consequently, apparent temporal variations may arise from changing viewing geometry rather than genuine magnetic evolution. A radial projection correction cannot recover the unmeasured transverse field (Leka et al., 2017).

As a conservative starting point, SSC recommends restricting quantitative magnetic extrapolation studies to observations within approximately 30° of the solar disc centre.

| Angular distance from disc centre | Recommendation |
| --- | --- |
| 0–30° | Preferred observational range |
| Above 30° to 45° | Interpret cautiously |
| Above 45° to 60° | Significant projection concerns |
| Beyond 60° | Avoid quantitative interpretation without independent validation |

These are recommended selection guidelines, not experimentally established SSC accuracy thresholds or automatic software cutoffs. Use the heliocentric viewing angle, not central meridian distance alone; latitude also matters. The catalogue centroid viewing cosine `mu` gives the angle through $\theta = \arccos(\mu)$; inspect coverage across extended regions as well. The numerical projection cutoff described in the [model documentation](../POTENTIAL.md#local-orthographic-grid-and-boundary-conditions) does not certify scientific accuracy.

Long-duration magnetic tracking studies extending towards the limb should preferentially use vector magnetograms. Even these require suitable quality and viewing-angle checks.

## Applicability to magnetically complex regions

Potential-field extrapolation cannot reconstruct the electric currents or non-potential magnetic energy associated with magnetic shear and twist. Researchers should particularly limit their expectations when investigating:

- Delta sunspots and interacting opposite polarities.
- Strongly sheared or twisted magnetic configurations.
- Magnetic reconnection and pre-flare energy accumulation.
- Magnetic helicity and current-carrying flux ropes.

For such investigations, NLFFF extrapolation using vector magnetic observations is generally more physically appropriate, although it introduces additional assumptions and uncertainties (Wiegelmann & Sakurai, 2021). A more sophisticated extrapolation alone cannot recover the missing transverse photospheric field from SSC's LOS input.

## Applications to solar flare research

Korsós et al. (2020) investigated the weighted horizontal magnetic field gradient as a flare precursor using potential and nonlinear force-free extrapolations. They compared both approaches in four flaring active regions and subsequently used potential fields for a sample of 13 selected flaring regions. For their particular proxy, the cheaper potential-field model sometimes provided comparable or better lead times, motivating its use for computational efficiency. The study did not include a non-flaring control sample.

This is evidence for the potential usefulness of a specific model-derived diagnostic, not validation of the physical accuracy of potential fields in complex flaring regions. It does not establish that potential fields reconstruct magnetic shear, currents, or free energy, nor does it validate SSC's implementation or its flare-prediction capability.

## Recommended applications

| Scientific investigation | Suitability |
| --- | --- |
| Magnetic field strength as a function of height above simple sunspots | Recommended as a model-based estimate |
| Statistical comparison of simple sunspots | Recommended with consistent selection criteria |
| Short-term magnetic evolution near disc centre | Suitable with caution |
| Potential overlying field and decay index | Suitable with model-quality checks |
| Limb-to-limb magnetic evolution | Not recommended using LOS alone |
| Reconstruction of non-potential magnetic shear and twist | Not supported |
| Free magnetic energy accumulation | Not supported |
| Reconstruction of complex pre-flare magnetic structures | Requires more sophisticated modelling |

SSC prioritises computational accessibility and reproducibility. Extrapolated field strengths, magnetic pressure, energy density, decay indices and critical heights are model-dependent estimates, not direct observations. Inspect the [model quality flags](../POTENTIAL.md#data-products-and-model-quality-flags) and test sensitivity to domain size, viewing geometry and height sampling. Passing numerical checks does not demonstrate physical accuracy.

## References

- Korsós et al. (2020). [Solar Flare Prediction Using Magnetic Field Diagnostics above the Photosphere](https://doi.org/10.3847/1538-4357/ab8fa2). *The Astrophysical Journal*, 896, 119.
- Wiegelmann & Sakurai (2021). [Solar force-free magnetic fields](https://doi.org/10.1007/s41116-020-00027-4). *Living Reviews in Solar Physics*, 18, 1.
- Leka, Barnes & Wagner (2017). [Evaluating (and Improving) Estimates of the Solar Radial Magnetic Field Component from Line-of-Sight Magnetograms](https://arxiv.org/abs/1701.04836).

---

**See also:** [Known issues](index.md) · [1. Readiness and general limitations](../KNOWN_ISSUES.md) · [2. Dark-umbra U-Net dropout](dark-umbra-dropout.md) · [4. Early-mission HMI HARP header rotation mismatch](mharp-header-rotation.md) · [5. JSOC bulk export limits and polling reliability](jsoc-export-limits.md)

**Methods:** [4. Magnetic structure and potential fields](../POTENTIAL.md)
