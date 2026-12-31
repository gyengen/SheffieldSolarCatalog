# 3. Area, coordinates, and magnetic flux

SSC rotates the continuum image and magnetogram north up, corrects continuum limb darkening, and checks their grid alignment before running whole-spot segmentation and HARP bitmap alignment. From the resulting masks it then computes heliographic coordinates, surface areas, and radial magnetic field estimates from line-of-sight magnetograms.

## Prepare a common image grid

SSC rotates each image north up and checks grid alignment (see [1. Image alignment and HARP membership](../ALIGNMENT.md)). Array indices use `[y, x]` (row, column), whereas the World Coordinate System (WCS) expects pixel coordinates in `(x, y)` order. SSC transforms each mask's unweighted pixel centroid to helioprojective coordinates and then to Stonyhurst heliographic latitude and longitude. Alignment checks do not compensate for solar rotation between exposures.

### Correct limb darkening {#correct-limb-darkening}

For the continuum image, let $\rho = r / R_{\odot,\text{px}}$ be radial distance from apparent disc centre divided by the apparent solar radius in pixels, and let $q = \sqrt{1 - \rho^2}$. SSC divides out solar limb darkening using wavelength-dependent quadratic coefficients $u$ and $v$ (Cox 2000, *Allen's Astrophysical Quantities*):

$$
I_{\text{corrected}} = \frac{I_{\text{observed}}}{1 - u - v + u q + v q^2}
$$

SSC masks continuum pixels beyond $0.99\,R_\odot$ (and magnetogram pixels beyond $1.0\,R_\odot$).

## Measure the surface area

The projected footprint `n_pixels` counts image pixels. For solar surface area, let $B$ and $L$ be heliographic latitude and longitude in radians, with subscripts $x$ and $y$ denoting centred finite differences per pixel (wrapping each local longitude difference to the shortest angle across $0^\circ / 360^\circ$):

$$
J = \cos(B)\,\left|\frac{\partial L}{\partial x}\frac{\partial B}{\partial y} - \frac{\partial L}{\partial y}\frac{\partial B}{\partial x}\right|
$$

Summing $J$ over all mask pixels yields the solid angle $\Omega$ in steradians (the implementation differentiates in degrees and converts by $(\pi/180)^2$). With the IAU 2015 nominal solar radius $R_\odot = 695{,}700\,\text{km}$, the surface area is:

$$
A_{\text{km}^2} = R_\odot^2\,\Omega, \qquad A_{\text{MSH}} = \frac{10^6\,\Omega}{2\pi}
$$

where MSH denotes millionths of a solar hemisphere. Applying an additional $1/\mu$ foreshortening factor would double-count the projection. *(WCS pixel-to-sky projection uses each FITS header's `RSUN_REF` (`696,000 km` for HMI), whereas physical `area_km2`, magnetic flux, and orthographic potential-field grids all use the IAU 2015 radius `695,700 km`; expect a `0.086%` difference in `area_km2` and flux when comparing against `696,000 km` catalogues such as HMI SHARP, while `area_msh` and `area_deg2` are radius-independent.)*

An independent secondary estimator (`spherical_area_*`) splits the four WCS-transformed corners of each pixel into two spherical triangles:

- Missing central coordinates or invalid neighbours required for a centred derivative make the Jacobian pixel area undefined (longitude is singular at exact poles); the corner estimator requires four finite transformed corners. Any missing pixel contribution makes the affected estimator's total undefined.
- Both estimators share the same mask and WCS. In the 1 July 2023 reference observation, the largest whole spot (local ID 3) has 7,235 pixels that yield `388.401141 MSH` (Jacobian) and `388.401114 MSH` (spherical corners), confirming numerical consistency conditional on the mask and WCS, not mask accuracy.

> **Cross-catalogue area conventions.** Absolute whole-spot areas and umbra-to-whole-spot area fractions are inherently catalogue- and boundary-definition-dependent across independently produced solar records (reflecting differences in optics, seeing, pore inclusion, and how the gradual penumbra–quiet-Sun transition is contoured; [Balmaceda et al. 2009](https://doi.org/10.1029/2009JA014299); [Győri, Ludmány & Baranyi 2017](https://doi.org/10.1093/mnras/stw2667)). See [Case Study 3](../gallery/cross-catalog.md) for a symmetric comparison of SSC whole-spot, umbral, and penumbral areas against Debrecen HMIDD, Debrecen DPD, and NOAA/SWPC SRS.

## Interpret the coordinates

- `lat_deg` and `lcm_deg` give Stonyhurst heliographic latitude and longitude (central meridian distance from the Sun–Earth line).
- `lon_deg` gives observer-corrected Carrington longitude: $(\text{lcm\_deg} - \text{HGLN\_OBS} + \text{CRLN\_OBS}) \bmod 360^\circ$, removing SDO's geosynchronous longitude parallax (`HGLN_OBS`, up to $\pm 0.015^\circ$) and matching SunPy's `HeliographicCarrington` frame. Wrap longitude differences into $[-180^\circ, 180^\circ)$ when comparing catalogues, and match observation timestamps and conventions.
- `theta_deg` is the image-plane position angle measured from $+x$ towards $+y$.

## From the LOS magnetogram to flux

HMI supplies the signed line-of-sight (LOS) magnetic field $B_{\text{LOS}}$. Under a locally radial-field assumption and parallel-ray projection at each pixel, with observer Stonyhurst latitude and longitude $(B_0, L_0)$ and pixel coordinates $(B, L)$, SSC computes:

$$
p = \sin(B_0)\sin(B) + \cos(B_0)\cos(B)\cos(L - L_0), \qquad B_{r,\text{est}} = \frac{B_{\text{LOS}}}{p} \quad (p > 0)
$$

Pixels with $p \le 0$ are left undefined. Small $p$ near the limb amplifies noise and errors from inclined fields. The separate `mu` column records the finite-distance viewing cosine at the feature **centroid** and cannot invert the pixel-by-pixel conversion. Retain the raw magnetogram when comparing against LOS catalogues.

On magnetogram rows, `mean` averages finite signed $B_{r,\text{est}}$ with equal pixel weights, whereas integrated magnetic flux weights each pixel by its surface area $A_i$ in $\text{km}^2$ ($1\,\text{km}^2 = 10^{10}\,\text{cm}^2$, with $B$ in G and $\Phi$ in Mx):

$$
\Phi = 10^{10} \sum_i B_{r,\text{est},i}\, A_i, \qquad \Phi_{\text{unsigned}} = 10^{10} \sum_i \left|B_{r,\text{est},i}\right| A_i
$$

SSC withholds flux if a mask lacks complete usable field or area samples, though `mean` may still be reported. Compare [catalogue magnetic measurements](../guide/analyse.md#1-explore-available-measurements) with [4. Magnetic structure and potential fields](../POTENTIAL.md), which remaps onto a local orthographic grid. Optional **potential-field extrapolation products are experimental.** *(Note: `ssc 0.4.x` metadata and FITS headers retain `MAGSTAT="experimental"` for schema compatibility.)*

## Reference observation

The single-observation examples and figures use the **1 July 2023, 12:00:00 TAI** SDO/HMI observation (`11:59:23 UTC` nominal slot; continuum exposure start `DATE-OBS` = `11:59:08.900 UTC`; TAI was 37 s ahead of UTC in 2023). The highlighted active region is **NOAA 13354 (HARP 9729)**.

![Whole spots in cyan and umbrae in pink on the HMI continuum](../assets/masks.png)

Processed on CPU with the published U-Net weights, the cyan boundaries enclose **17,197 whole-spot pixels**, including **3,972 umbral pixels** outlined in pink.

![Estimated radial field in NOAA 13354](../assets/field.png)

The magnetic panel shows the estimated radial field (blue negative, red positive, saturated at ±1,500 G).

The [archived inputs](https://github.com/cjing00923/Automated-Sunspot-Segmentation/tree/5e3658a389f2ac27c751eef303481dedc1645c8a/ssc_data/data) match the [reference file checksums](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/tests/data/hmi-20230701.json). SDO/HMI images courtesy of NASA/SDO and the HMI science team.

See [1. Verification results](../../VERIFICATION.md) and [Known issues](../KNOWN_ISSUES.md) before using these measurements in a study.

---

[Methods overview](index.md) · [← 2. Sunspot segmentation](../MODEL_CARD.md) · [Next: 4. Magnetic structure and potential fields →](../POTENTIAL.md)
