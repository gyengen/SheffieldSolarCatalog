"""Prepare raw HMI images for detection (needs SunPy and AstroPy)."""

from __future__ import annotations

import numpy as np


def _with_data(smap, data):
    """A new map with the same metadata and different data."""
    import sunpy.map

    return sunpy.map.Map(data, smap.meta)


MODEL_LIMB_CUT = 0.99


def prepare_pair(continuum, magnetogram):
    """Prepare independent maps, keeping invalid samples masked through rotation."""
    return prepare_map(continuum, "continuum"), prepare_map(magnetogram, "magnetogram")


def prepare_map(smap, kind, *, radial=True):
    """Rotate data and its validity support together, with NaN outside the image."""
    if getattr(smap, "detector", None) != "HMI":
        raise ValueError("only SDO/HMI images are supported")
    data = np.asarray(smap.data)
    valid = np.isfinite(data)
    if getattr(smap, "mask", None) is not None:
        valid &= ~smap.mask
    if not valid.any():
        raise ValueError(f"{kind} has no valid pixels")
    # SunPy applies the interpolation footprint to its NaN mask separately.
    smap = _with_data(smap, np.where(valid, data, np.nan))
    ny, nx = data.shape
    smap = smap.rotate(method="scipy", missing=np.nan)
    dy, dx = np.subtract(smap.data.shape, (ny, nx))
    if dy < 0 or dx < 0:
        raise ValueError("rotation reduced the input field of view")
    if dy or dx:
        from astropy import units as u

        lo = np.array([dx // 2, dy // 2])
        smap = smap.submap(lo * u.pix, top_right=(lo + [nx - 1, ny - 1]) * u.pix)
    if kind == "continuum":
        smap = limb_darkening_correct(smap, limb_cut=MODEL_LIMB_CUT)
    elif radial:
        smap = los_to_bz(smap)
    return cut_limb(smap)


def limb_darkening_correct(observation, limb_cut=False):
    """Remove limb darkening from a continuum map (5th-order polynomial fit
    to the constants of Cox, *Allen's Astrophysical Quantities*, 4th ed.,
    2000; valid for 4000-15000 A).

    Pixels farther than ``limb_cut`` solar radii from the centre become NaN.
    IDL equivalent: ``limb_dark.pro`` in SolarSoft.
    """
    wavelength = observation.wavelength.value
    if wavelength < 4000 or wavelength > 15000:
        raise ValueError("The wavelength of the observation must be between 4000 and 15000 A.")

    nx, ny = int(observation.dimensions.x.value), int(observation.dimensions.y.value)
    x_center = observation.reference_pixel[0].value
    y_center = observation.reference_pixel[1].value
    radius = observation.rsun_obs.value / observation.scale[0].value

    a = np.array(
        [-8.9829751, 0.0069093916, -1.8144591e-6, 2.2540875e-10, -1.3389747e-14, 3.0453572e-19]
    )
    b = np.array(
        [9.2891180, -0.0062212632, 1.5788029e-6, -1.9359644e-10, 1.1444469e-14, -2.599494e-19]
    )
    powers = [1, wavelength, wavelength**2, wavelength**3, wavelength**4, wavelength**5]
    ul = sum(a * powers)
    vl = sum(b * powers)

    # Array axes are (row, column) = (y, x); broadcasting avoids two full grids.
    y_grid, x_grid = np.ogrid[:ny, :nx]
    dist = np.sqrt((x_grid - x_center) ** 2 + (y_grid - y_center) ** 2) / radius
    dist[dist > 1] = np.nan

    cos_theta = np.cos(np.arcsin(dist))
    limb_filter = (1 - ul - vl + ul * cos_theta) + vl * cos_theta**2

    data = observation.data / limb_filter
    if limb_cut is not False:
        data[dist > limb_cut] = np.nan
    return _with_data(observation, data)


def los_to_bz(observation, *, parent=None, origin=(0, 0)):
    """Estimate the radial field ``Bz`` from a line-of-sight magnetogram.

    Reference: Hagyard, M. J., 1987, Solar Physics 107, 2 (changes in measured
    vector magnetic fields when transformed into heliographic coordinates).
    """
    from astropy import units as u

    # Evaluate the WCS at actual pixel centres. Interpolating integer
    # arcsecond corners shifts the sampling and ignores image distortion.
    reference = observation if parent is None else parent
    b0 = reference.carrington_latitude.to_value(u.rad)
    l0 = reference.heliographic_longitude.to_value(u.rad)
    ny, nx = observation.data.shape
    radial = np.full((ny, nx), np.nan)
    # Bound temporary coordinate arrays even for a 4096 x 4096 disk.
    for start in range(0, ny, 128):
        rows = slice(start, min(start + 128, ny))
        y, x = np.mgrid[start : rows.stop, :nx]
        coords = reference.pixel_to_world(
            (x + origin[0]) * u.pix, (y + origin[1]) * u.pix
        ).heliographic_stonyhurst
        lat = coords.lat.to_value(u.rad)
        lon = coords.lon.to_value(u.rad)
        mu = np.cos(b0) * np.cos(lat) * np.cos(lon - l0) + np.sin(b0) * np.sin(lat)
        # The radial-field approximation is undefined at the tangent.
        np.divide(observation.data[rows], mu, out=radial[rows], where=mu > 0)
    return _with_data(observation, radial)


def cut_limb(observation):
    """Replace everything outside the solar disk with NaN."""
    ny, nx = observation.data.shape
    x_center, y_center = (pixel.value for pixel in observation.reference_pixel)
    scale = (observation.scale[0].value + observation.scale[1].value) / 2
    radius = int(observation.rsun_obs.value / scale)
    y, x = np.ogrid[:ny, :nx]
    data = np.array(observation.data, dtype=float, copy=True)
    data[(x - x_center) ** 2 + (y - y_center) ** 2 > radius**2] = np.nan
    return _with_data(observation, data)
