# 3. Area, coordinates, and magnetic flux

Once the continuum, magnetogram, and HARP bitmaps are aligned and segmented, SSC corrects continuum limb darkening and computes heliographic coordinates, surface areas, and radial magnetic field estimates.

## Prepare a common image grid

SSC rotates each image north up and checks grid alignment (see [Image alignment and HARP membership](../ALIGNMENT.md)). Use array indices `[y, x]` for row and column; the world coordinate system (WCS) expects pixel coordinates in `(x, y)` order. SSC transforms the unweighted centroid of each mask to helioprojective coordinates, then to Stonyhurst latitude and longitude.

For the continuum, let ρ be distance from the apparent disc centre divided by the apparent solar radius in pixels. With **q = √(1 − ρ²)**, SSC corrects limb darkening using wavelength-dependent coefficients u and v:

> I<sub>corrected</sub> = I<sub>observed</sub> / (1 − u − v + uq + vq²)

SSC excludes continuum pixels beyond 0.99 solar radii. The alignment checks do not correct for solar rotation between exposures.

## Measure the surface area

The projected footprint `n_pixels` counts image pixels. For surface area, let B and L be heliographic latitude and longitude in radians. A subscript x or y denotes a centred derivative per image pixel. SSC wraps each local longitude difference to the shortest angle before differentiation:

> J = cos(B) |L<sub>x</sub>B<sub>y</sub> − L<sub>y</sub>B<sub>x</sub>|

Sum J over the mask to obtain solid angle Ω in steradians. The implementation uses degrees for the gradients and converts the sum by (π/180)². With R = 695,700 km, the surface area is **R²Ω** in km² or **10⁶Ω / (2π)** in millionths of a solar hemisphere (MSH). Applying another foreshortening factor would count the projection twice.

The second estimator splits the four transformed corners of each pixel into two spherical triangles. A missing central coordinate or an invalid neighbour required for a centred derivative makes the Jacobian pixel area undefined. Longitude is singular at an exact pole. The corner estimator requires four finite transformed corners. Any missing geometric contribution makes the total for the affected estimator undefined. Both methods share the mask and WCS. In the [worked example](../gallery/geometry.md), the same 7,235 pixels give 388.401141 and 388.401114 MSH. Their agreement tests numerical consistency for this spot; it cannot establish the accuracy of the mask or of the WCS itself.

## Interpret the coordinates

`lcm_deg` gives the Stonyhurst longitude. SSC computes `lon_deg` as **(lcm_deg + CRLN_OBS) mod 360°**. When comparing longitudes, wrap their difference into [−180°, 180°). Match the observation times and coordinate conventions before interpreting a residual. `lat_deg` is the Stonyhurst latitude, while `theta_deg` is an image-plane angle from positive x towards positive y.

## From the LOS magnetogram to flux

HMI supplies the signed line-of-sight (LOS) field. SSC assumes a locally radial field and uses a parallel-ray approximation at each pixel. Let B₀ and L₀ be the observer latitude and Stonyhurst longitude, and B and L the pixel latitude and longitude in the same frame:

> p = sin(B₀) sin(B) + cos(B₀) cos(B) cos(L − L₀)
>
> B<sub>r,est</sub> = B<sub>LOS</sub> / p, for p > 0

Samples with p ≤ 0 remain undefined. Small p amplifies noise and sensitivity to inclined fields. The separate `mu` diagnostic uses the observer distance and the apparent separation of the **centroid**; it cannot undo a pixel-by-pixel conversion. Retain the original magnetogram for comparison with a catalogue reporting LOS measurements.

On magnetogram rows, `mean` averages finite signed radial estimates with equal pixel weights. Magnetic flux weights each pixel by its surface area A in km². For field in gauss and flux in maxwells:

> Φ = 10¹⁰ Σ B<sub>r,est</sub> A
>
> Φ<sub>unsigned</sub> = 10¹⁰ Σ |B<sub>r,est</sub>| A

SSC withholds flux when the mask lacks complete usable field or area samples, though a mean may still be available. Compare the [magnetic example](../gallery/magnetism.md) with the optional [potential-field calculation](../POTENTIAL.md), which uses a separate remapped grid. All magnetic products are experimental.

## Reference observation

The homepage shows the **1 July 2023, 12:00:00 TAI** SDO/HMI record. This slot corresponds to 11:59:23 UTC, and the continuum exposure began at 11:59:08.9 UTC. The full disc uses false colour and enhanced contrast for display. The outlined region is NOAA 13354, HARP 9729.

![Whole spots in cyan and umbrae in pink on the HMI continuum](../assets/masks.png)

SSC 0.2.0.dev18 processed this observation on CPU using the released U-Net. The cyan boundaries enclose 17,197 whole-spot pixels in this patch, including 3,972 umbral pixels outlined in pink. These counts describe one observation at its original sampling.

![Estimated radial field in NOAA 13354](../assets/field.png)

The magnetic view shows the radial field estimated from a line-of-sight measurement under a radial-field assumption. Blue represents negative values and red positive values, with the display saturated at ±1,500 G. The assumption becomes particularly sensitive to viewing geometry near the limb. Magnetic outputs remain experimental.

The [archived inputs](https://github.com/cjing00923/Automated-Sunspot-Segmentation/tree/5e3658a389f2ac27c751eef303481dedc1645c8a/ssc_data/data) are identified by the [reference file checksums](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/tests/data/hmi-20230701.json). Images courtesy of NASA/SDO and the HMI science team.

See [verification results](../VERIFICATION.md) and [known limitations](../KNOWN_ISSUES.md) before using these measurements in a study.
