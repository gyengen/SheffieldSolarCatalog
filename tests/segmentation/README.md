# Feature identification and segmentation

Does SSC construct the intended masks and preserve unresolved spots?

## Method

Compare the two-cluster solution with exhaustive minimisation. Exercise relative contrast limits, multiple cores, mask containment, missing samples and controlled probability-map diagnostics (`nn_mean_probability` and four-connected `nn_boundary_probability`). Compare blended predictions with a numerical reference. A generated circle checks recovery of a known core.

## Reference and acceptance criteria

The exhaustive two-means solution supplies an independent numerical reference. Tests assert classification at the specified relative contrast limits, correct parent IDs, containment of dark pixels within the whole spot, and agreement within `1e-12` for controlled mask and four-connected inner-boundary probability diagnostics (without requiring trained weights or GPU). The [generated circle](../../TESTING.md) provides known masks. CPU and optional CUDA blending use the same reference calculation.

## Limits

This suite checks initialised weights. The [environment suite](../environment/) separately exercises a verified local checkpoint. Fixture agreement does not measure observational completeness or the accuracy of released model weights.

## Run this category

Run from the repository root with `python -m pytest tests/segmentation -v -ra`.

- [Mask refinement and inference](test_mask_refinement_and_inference.py)
- [Umbra separation](test_umbra_separation.py)

[All objectives](../README.md) · [Test requirements](../../TESTING.md)
