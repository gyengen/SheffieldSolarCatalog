# Validation evidence for 0.2.0.dev8

> Historical dev8 record. For the dev18 relative contrast method see [umbra separation](MODEL_CARD.md#umbra-separation).

> For dev14 see the [current verification report](../VERIFICATION.md). The dev8 evidence below predates checkpoint receipt. For dev9 see the [model guide](MODEL_RELEASE.md) and the new release notes. The baseline remains available for comparison.

## Segmentation and position

The [new tests](../tests/segmentation/test_umbra_separation.py) compare the one-dimensional K-means solver with exhaustive error calculations, check the exact peak cutoffs and verify multi-core association, bright and dark backgrounds, missing pixels, and unsplit records after reopening. The analytic circle has 697 whole-spot pixels, 109 core pixels and 588 surrounding pixels. Both the current split and legacy comparator recover that synthetic core exactly. This exercise cannot discriminate their solar performance.

At the synthetic reference pixel, the measured Stonyhurst latitude is 3°. Moving one pixel in x changes the helioprojective x coordinate by 0.5 arcsec and crosses the chosen Carrington zero. The test checks the wrapped longitude and the unchanged y coordinate. The real-data stress test feeds real HMI intensities through the split using a test-only continuum mask below 90% of the finite disk median. It checks containment and intensity ordering. It provides no labelled accuracy estimate.

The numerical area comparison recorded in dev5 is reproduced by this version. The historical timings below retain their original scope.

These are engineering results for a development build. No trained checkpoint, labelled evaluation set, live JSOC export or CUDA device was available for validation.

## Real HMI observation

The reference pair at 2023-07-01 12:00:00 TAI was checked with 17 Mharp bitmaps, of which ten were numbered. The nine control points showed a maximum continuum-to-magnetogram offset of 3.21 × 10⁻¹⁰ pixel. The regional radial conversion uses the original parent WCS at the original absolute pixel centres. All ten converted subarrays matched a full-disk calculation, including the NaN locations. Maximum absolute difference was 0 G on this observation. A single CPU run took 6.33 s for the global field transform and 1.21 s for the ten regional transforms. These timers exclude acquisition, rotation, segmentation, measurement and rendering. They quantify this operation only.

Four pairs of numbered HARP boxes shared 598, 309, 2 and 1,142 pixels admitted by the bitmap rule. These figures concern eligible bitmap pixels. Without trained predictions one cannot determine how many shared pixels actually belong to detected sunspots. SSC records pairwise overlap of accepted spot masks and retains the existing bitmap rule.

## Area comparison

### Independent calculations

The heliographic transformation already accounts for the projection onto the solar surface. A longitude interval spans a smaller physical distance at higher latitude. Also, each image axis can change both heliographic coordinates. The primary method computes the local surface element from latitude B and longitude L using

$$
dA = R^2 \cos(B)\, |L_x B_y - L_y B_x|\,dx\,dy .
$$

Here the angles are in radians. This is equivalent to the absolute Jacobian of longitude and sine latitude times the squared radius, consistent with the standard equal-area coordinates in [Sun for the HMI Team, Eq. 2](https://arxiv.org/abs/1309.2392). In code, the angular derivatives are expressed in degrees, and the result stays in square degrees until conversion to physical units. There is no further division by the line-of-sight cosine.

For an independent check, the second routine maps the four pixel corners into three-dimensional unit vectors and sums the signed spherical excesses of two triangles. This estimates the finite footprint by great-circle edges. The Jacobian approximates the local area at the centre. Both use the same image WCS, so their agreement cannot rule out a common pointing or calibration error.

### Repeating the checks

The [testing guide](../TESTING.md) gives the commands and numerical tolerances. The [offline HMI tests](../tests/geometry/test_hmi_reference_geometry.py) use the saved pointing data and masks. The [full-resolution tests](../tests/geometry/test_image_registration_and_harp_membership.py) verify those masks and the magnetic measurements with the original FITS files. Each case has a [recorded outcome](../test-results/archive/README.md).

### Analytic tests

For a latitude-longitude rectangle, the solid angle in steradians is ΔL × (sin B₂ − sin B₁). The test integrates 64 × 64 pixels over a one-degree by one-degree rectangle at latitudes 0°, 35.21°, 60° and −60°. The primary result must agree within 10⁻⁷ relative error in square degrees, millionths of a hemisphere and square kilometres. Other tests cover a quarter turn, mirroring, shear, a longitude wrap, a missing coordinate, one-pixel cutouts and strip boundaries.

### HMI comparison on 1 July 2023

Each row is a 32 × 32 pixel geometric test patch with all 1,024 pixels valid. These are not independently labelled sunspots. The relative errors use the spherical-corner calculation as the denominator. Only the validation code reproduces the former gradient product.

| Latitude | Longitude from central meridian | Earlier area in deg² | Jacobian in deg² | Corners in deg² | Earlier difference | Jacobian difference |
|---:|---:|---:|---:|---:|---:|---:|
| 3.04° | −0.33° | 0.951384 | 0.950035 | 0.950035 | +0.14% | +0.0000024% |
| 35.21° | −0.41° | 1.380584 | 1.127935 | 1.127935 | +22.40% | +0.0000092% |
| 34.60° | 39.76° | 1.730575 | 1.448815 | 1.448815 | +19.45% | +0.0000126% |
| 70.42° | −1.03° | 7.585775 | 2.533713 | 2.533701 | +199.39% | +0.0004702% |
| 1.33° | 66.27° | 2.389129 | 2.394271 | 2.394263 | −0.21% | +0.0003484% |

For the 35.21° test the old 66.9326 MSH becomes 54.68385 MSH. The independent corner estimate is 54.68385 MSH at this precision. This percentage cannot be applied uniformly to an earlier catalogue.

The ten numbered HARP footprints included 444,716 eligible pixel samples with finite continuum and bitmap value greater than one. All had finite values under both estimators. The largest absolute difference between the two total areas of any one footprint was 0.0141%. The maximum individual-pixel difference was 0.0250%. Overlapping footprints can count a sample more than once. This check tests the geometry on one image and does not measure segmentation accuracy.

[Reproduction script](https://github.com/gyengen/SheffieldSolarCatalog/blob/88b5dc05dbab00e96c3111378ab28e3226fcc646/benchmarks/hmi_geometry.py) and [raw results](https://github.com/gyengen/SheffieldSolarCatalog/blob/88b5dc05dbab00e96c3111378ab28e3226fcc646/benchmarks/hmi-20230701.json)

## Synthetic workflow benchmark from dev4

These historical timings predate the dev5 area correction. Linux CPU, Python 3.12, generated 96 × 96 pixel FITS with a deterministic outer-mask substitute. Results include the application and dependencies in process memory, 50 ms polling and SQLite snapshots. The first three runs used the same process, starting with the single-slot case. The final figure test ran in a fresh process. First-use imports and concurrent load affect this small benchmark.

| Slots | Products | Wall time | Peak RSS | Integrity checks |
|---:|---|---:|---:|---:|
| 1 | SQLite | 6.89 s | 250.5 MiB | 5 |
| 24 | SQLite | 7.32 s | 251.6 MiB | 78 |
| 100 | SQLite | 32.43 s | 252.2 MiB | 318 |
| 1 | SQLite, CSV, FITS, PNG and PDF | 10.01 s | 547.0 MiB | 12 |

All four runs reported zero gaps and passed integrity checks. The difference between 24 and 100 slots was below 1 MiB in this workload. Measuring production throughput and memory still requires 4096 × 4096 input, trained inference and representative product settings.

The [archived benchmark directory](https://github.com/gyengen/SheffieldSolarCatalog/tree/88b5dc05dbab00e96c3111378ab28e3226fcc646/benchmarks/) includes raw machine-readable reports. `ssc.validation.compare_umbrae(group, reference=mask)` compares the current result and the frozen dev7 MorphACWE comparator with the same registered reference. Neither the comparator nor the reference changes production results. The tile test checks threshold crossings and probability arithmetic against independent NumPy cosine blending. Trained CPU/GPU equivalence, reference maximum blending and scientific agreement on labelled masks remain release checks.

