# Preparing the Sheffield Solar Catalog software paper

> Historical dev8 record. For the dev18 relative contrast method see [umbra separation](MODEL_CARD.md#umbra-separation).

> For the current installation checks, including dev14 inference with published weights, see [verification](../VERIFICATION.md). The dev8 evidence below predates checkpoint receipt. For dev9 see the [model guide](MODEL_RELEASE.md) and the new release notes. The baseline remains available for comparison.

**Research preview 0.2.0.dev8 · 14 December 2026**

SSC links intensity and magnetic measurements for individual sunspots in a common pixel geometry. A study can regenerate the selected observations, follow each umbra to its parent, inspect incomplete coverage and retrieve the input and model identities behind a measurement. These capabilities are the software contribution. The underlying segmentation methods have published precedents. Their integration in this release still requires evaluation on independent solar observations.

## What the evidence supports

| Claim | Evidence in this distribution | Limit |
|---|---|---|
| The outer model is intended to identify the entire sunspot | [Chen et al. (2025)](https://doi.org/10.3847/1538-4357/adac5e), the [reference implementation](https://github.com/cjing00923/Automated-Sunspot-Segmentation), a CPU forward pass and independent tile arithmetic tests | No trained checkpoint was available. The SSC cosine-weighted tile merge differs from the original maximum merge. |
| Two intensity clusters can be fitted within eligible masks | [Wang et al. (2026), Section 3.3](https://doi.org/10.3847/1538-4357/ae22d6), an exact solver checked by exhaustive comparison, a known synthetic core and a real-intensity stress test | The published correlation of 0.97 is between daily total sunspot numbers and WDC-SILSO. It supplies no pixel-level umbra accuracy for SSC. |
| Positions and areas are numerically tested given the supplied masks and WCS | Known reference pixel, displacement, longitude wrap, analytic surface integrals, independent corner integration and five real HMI patches | The two area estimates share pointing information. Neither tests where the solar boundary should have been drawn. |
| Magnetic and derived measurements are experimental | Synthetic flux checks, full-disk and regional radial conversions, analytic potential-field tests, domain sensitivity checks and a real patch | The radial approximation and field extrapolation require independent physical validation. Modelled fields at height are predictions. |
| A run can be inspected and repeated | Configuration round trip, source and model identity checks, file hashes, offline replay, recovery tests, coverage and per-test reports | JSOC access, checkpoint hosting, GPU inference and cross-machine numerical agreement still need verification. |

See the [verification record](../VERIFICATION.md), [specific test outcomes](../test-results/README.md), [fixed parameters](PARAMETERS.md) and [geometric comparisons](VALIDATION.md).

## Suggested wording for the methods section

The Sheffield Solar Catalog associates sunspot masks with co-registered continuum images and line-of-sight magnetograms from SDO/HMI. The U-Net architecture follows Chen et al. (2025), who used MorphACWE to generate training labels. The network predicts the entire spot, including any umbrae. SSC combines overlapping tile probabilities by cosine-weighted averaging and intersects the resulting mask with numbered HMI active-region patches. Each retained eight-connected component receives a local identifier.

To locate umbrae, SSC adapts the intensity-based classification of Wang et al. (2026). It constructs a histogram of the corrected continuum intensity in each component, on a common 256-level scale per observation. Two peaks must satisfy minimum height, prominence and separation thresholds of 10 pixels, 2 counts and 90 bins, respectively. SSC then minimises the within-cluster sum of squares for two intensity classes over the foreground pixels of each qualifying component. Connected components of the darker class define candidate umbrae. The background is excluded from fitting, whereas the published counting procedure groups it with the darker class. Components without a reliable split retain their whole-spot measurements. The catalogue records the number of such components to support analysis of selection effects.

Centroid coordinates are transformed through the image WCS. Surface area is the sum of the local spherical area elements over the mask, with a second calculation using the four corners of each pixel. Continuum and magnetic statistics refer to the same labelled footprint. The magnetic products assume a radial photospheric field when converting line-of-sight measurements. All magnetic diagnostics, including magnetic flux and optional potential-field profiles, are experimental.

For a real analysis, use the generated `METHODS.md` to supply the actual dates, sampling, input series, processing status, checkpoint identity, detections and requested heights. Review the text against the final subset and list any exclusions made after export. An archived methods draft always describes the entire run.

## Smallest useful validation study

1. **Freeze the software and inputs.** Obtain the approved trained weights, record their SHA-256, document permissions and training data overlap, archive the input file inventory and retain the exact tagged code. Choose held-out observations by active region and time, so adjacent frames of one region do not enter both development and evaluation.
2. **Annotate without using either method as truth.** Match time, HARP, WCS and pixel origin before reviewing independent whole-spot and core masks. Include quiet areas, low-contrast structures, pores, multiple cores, tile seams, overlapping HARPs and a range of disk positions. Document ambiguous labels and measure inter-annotator disagreement on a subset.
3. **Isolate the two errors.** Evaluate U-Net whole masks against manual whole spots. Evaluate the K-means stage first on the same manual outer masks as the legacy comparator, then on U-Net masks. Report how many components failed the peak screen and how many cores were lost during component filtering. A missed outer spot remains a miss in the end-to-end evaluation.
4. **Report distributions and denominators.** Include paired Dice, IoU, pixel precision and recall, component counts, parent association, missed cores, false positives and signed area differences. Report quiet images and unsplit images separately. Summarise by region and quantify uncertainty using independent active regions as the resampling unit. Compare the original maximum tile merge and SSC’s weighted merge using identical weights before assigning differences to the core detector.
5. **Keep the magnetic study separate.** Compare like-for-like flux estimates on identical footprints with independent field information. Stratify by viewing angle, quality and missing samples. For extrapolations vary domain extent and boundary coverage. Report uncertainties or retain the experimental designation.
6. **Repeat outside the development machine.** Run the wheel from a clean environment with local archived inputs, then a short JSOC acquisition. Compare source identities, slot coverage, masks, areas and flags. Run CPU and CUDA separately before claiming agreement or a speed-up.

## Scoring independent masks

For a processed `group`, supply co-registered two-dimensional binary arrays on its cutout grid. The following comparison keeps the outer prediction fixed between the two inner algorithms.

```python
from ssc.validation import compare_masks, compare_umbrae

outer_scores = compare_masks(group.whole_spot_mask, manual_whole)
core_scores = compare_umbrae(group, reference=manual_core)
print(outer_scores)
print(core_scores["reference"])
print(core_scores["legacy_vs_reference"])
```

`legacy_morphacwe` measures agreement between methods. It is not a truth score. `compare_masks` scores every input pixel. It reports components after SSC's normal size filter. Two empty masks have IoU and Dice of one by convention. Precision or recall with a zero denominator is undefined and appears as `None`. Exclude neither quiet cases nor missed detections silently. Mask shape alone cannot verify registration.

## Before public distribution

- Confirm the contributor list, software licence, third-party notices and model terms. The collective software author in the citation files is provisional. The two journal articles are references, separate from software authorship.
- Obtain the real model URL and checksum, confirm that a clean installation fetches precisely those bytes and archive the model card and training provenance.
- Complete the independent validation, agree the scope of any quantitative claims and include the actual results, figures, failure cases and limitations.
- Publish authorised software, weights and data as separately identifiable objects with versioned links. Add the software DOI to the final citation metadata after deposit. Retain the package, raw-data references, manifest, selected data dictionary and checksums needed to reproduce the paper.

The [release checklist](RELEASE.md) separates software, model, data and performance requirements. No public deposit or release has been made by preparing this preview.
