# Geometrical and spatial consistency

Do the continuum, magnetogram and HARP masks refer to the same pixels, and do those pixels have the correct surface area?

## Method

Apply known rotations, reflections and shifts. Reject incompatible coordinates and exclude strong-field pixels belonging to neighbouring patches. Compare calculated areas with analytical latitude bands and a separate pixel-corner calculation.

## Reference and acceptance criteria

Use the [saved geometry and masks](../data/) and [reference areas](../../benchmarks/hmi-20230701.json) alongside controlled grids. The full-disc check requires registration within 0.5 pixel and relative area differences below 0.0001 on each of five rectangles. The full suite, standalone geometry and direct pytest apply the same [reference comparison](../acquisition/). Only the original 19 file hashes permit exact replay. Changed pixels or selected headers fail the July reference comparison. Matching science with changed bytes skips exact replay.

## Limits

One exposure cannot characterise variation across instruments, observing times or all limb positions. Shared pointing errors can affect both area estimates.

## Run this category

Run `ssc self-test --suite geometry --data-dir PATH` on a local slot or run from the repository root with `python -m pytest tests/geometry -v -ra`.

- [HMI reference geometry](test_hmi_reference_geometry.py)
- [Image registration and HARP membership](test_image_registration_and_harp_membership.py)
- [Surface area](test_surface_area.py)

[All objectives](../README.md) · [Test requirements](../../TESTING.md)
