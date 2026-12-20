"""Area, coordinates and statistics of individual labelled features.

The primary area uses the full Jacobian from image pixels to heliographic
coordinates on a sphere. A second estimate uses spherical pixel corners.
For the equal-area coordinates see Sun (2022), arXiv:1309.2392, Eq. 2.
For position see Thompson (2006), A&A 449, 791.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

AREA_METHOD = "spherical_jacobian_v1"
COMPARISON_AREA_METHOD = "spherical_corners_v1"
SOLAR_RADIUS_KM = 695700.0
# one millionth of a solar hemisphere, in square degrees
MSH_DEG2 = 2 * np.pi * (180 / np.pi) ** 2 / 1e6
SPHERE_DEG2 = 4 * np.pi * (180 / np.pi) ** 2

STAT_NAMES = ("sum", "mean", "min", "max", "std")


def _jacobian_area(lat, lon):
    """Square degrees per pixel, excluding the one-pixel border of both grids.

    Let B be latitude and L longitude. The solid angle is
    cos(B) * abs(L_x * B_y - L_y * B_x) steradians for derivatives in
    radians per pixel. Taking both derivatives in degrees gives square
    degrees directly. Only the argument of cosine needs conversion.
    """

    def longitude_step(high, low):
        # Wrap each two-pixel difference locally. This also leaves invalid
        # coordinates local, unlike unwrapping a row containing NaNs.
        return ((high - low + 180.0) % 360.0 - 180.0) / 2.0

    b = lat[1:-1, 1:-1]
    bx = (lat[1:-1, 2:] - lat[1:-1, :-2]) / 2.0
    by = (lat[2:, 1:-1] - lat[:-2, 1:-1]) / 2.0
    lx = longitude_step(lon[1:-1, 2:], lon[1:-1, :-2])
    ly = longitude_step(lon[2:, 1:-1], lon[:-2, 1:-1])
    area = np.cos(np.deg2rad(b)) * np.abs(lx * by - ly * bx)
    # The derivatives use only neighbours, so also check the centre.
    # Longitude itself is singular at a heliographic pole.
    valid = np.isfinite(lon[1:-1, 1:-1]) & (np.abs(b) < 90.0) & np.isfinite(area)
    return np.where(valid, area, np.nan)


def heliographic_grid(image, bottom_left, top_right, shape):
    """Latitude, longitude and pixel area for a cutout of a full-disk map.

    Parameters
    ----------
    image : full-disk (prepared) ``sunpy.map.Map``.
    bottom_left, top_right : ``(x, y)`` pixel corners of the cutout.
    shape : ``(ny, nx)`` of the cutout.

    Returns
    -------
    lat, lon : Stonyhurst latitude / longitude in degrees (2D arrays).
    pixel_area : area of each pixel in square degrees (2D array).
    """
    from astropy import units as u

    ny, nx = shape
    x0, y0 = bottom_left
    if tuple(top_right) != (x0 + nx - 1, y0 + ny - 1):
        raise ValueError("inclusive ROI bounds disagree with cutout dimensions")

    # Sample the parent WCS one pixel beyond every edge. Thus the same
    # physical pixel gets the same centred derivative even for a 1x1 ROI.
    lat = np.empty(shape, dtype=float)
    lon = np.empty_like(lat)
    area = np.empty_like(lat)
    for first in range(0, ny, 128):
        end = min(ny, first + 128)
        y, x = np.mgrid[first - 1 : end + 1, -1 : nx + 1]
        sky = image.pixel_to_world((x0 + x) * u.pix, (y0 + y) * u.pix).heliographic_stonyhurst
        b = sky.lat.to_value(u.deg)
        longitude = sky.lon.to_value(u.deg)
        lat[first:end] = b[1:-1, 1:-1]
        lon[first:end] = longitude[1:-1, 1:-1]
        area[first:end] = _jacobian_area(b, longitude)
    return lat, lon, area


def spot_area(pixel_area, mask):
    """Foreshortening-corrected area of a spot.

    Returns ``dict(area_deg2, area_msh, area_km2)``: square degrees, millionths
    of a solar hemisphere, and square kilometres.
    """
    # Missing geometry must not silently reduce the measured area.
    a_deg2 = float(np.sum(pixel_area[mask]))
    return {
        "area_deg2": a_deg2,
        "area_msh": a_deg2 / MSH_DEG2,
        "area_km2": 4 * np.pi * SOLAR_RADIUS_KM**2 * (a_deg2 / SPHERE_DEG2),
    }


def spot_coordinates(image, bottom_left, mask):
    """Position of a spot's centre of mass.

    Returns ``x_arcsec, y_arcsec, r_arcsec, theta_deg, lat_deg, lon_deg,
    lcm_deg`` where ``lon_deg`` is Carrington longitude and ``lcm_deg`` the
    longitude from the central meridian.
    """
    y, x = ndimage.center_of_mass(mask)
    return _coordinates(image, [(x + bottom_left[0], y + bottom_left[1])])[0]


def _coordinates(image, centres):
    """Transform every feature centroid of an image in one WCS call."""
    from astropy import units as u

    xpix, ypix = np.array(centres, float).T
    points = image.pixel_to_world(xpix * u.pix, ypix * u.pix)
    x, y = points.Tx.to_value(u.arcsec), points.Ty.to_value(u.arcsec)
    helio = points.heliographic_stonyhurst
    lcm = helio.lon.to_value(u.deg)
    hgln_obs = image.heliographic_longitude.to_value(u.deg)
    crln_obs = float(image.meta.get("crln_obs", image.carrington_longitude.to_value(u.deg)))
    # Cosine of the angle between the surface normal and sightline at finite observer distance.
    distance = image.dsun.to_value(u.m)
    radius = image.rsun_meters.to_value(u.m)
    separation = np.arccos(np.clip(np.cos(points.Tx.rad) * np.cos(points.Ty.rad), -1, 1))
    columns = {
        "mu": np.sqrt(np.maximum(0, 1 - (distance * np.sin(separation) / radius) ** 2)),
        "x_arcsec": x,
        "y_arcsec": y,
        "r_arcsec": np.hypot(x, y),
        "theta_deg": np.degrees(np.arctan2(y, x)),
        "lat_deg": helio.lat.to_value(u.deg),
        "lon_deg": (lcm - hgln_obs + crln_obs) % 360.0,
        "lcm_deg": lcm,
    }
    return [{key: float(arr[i]) for key, arr in columns.items()} for i in range(len(centres))]


def spot_statistics(values, mask):
    """Sum, mean, min, max and standard deviation of the pixels in a spot."""
    v = values[mask & np.isfinite(values)]
    if not v.size:
        return dict.fromkeys(STAT_NAMES, np.nan)
    return dict(zip(STAT_NAMES, (v.sum(), v.mean(), v.min(), v.max(), v.std()), strict=True))


def measure_group(group):
    """Measure every spot of a :class:`~ssc.catalog.SunspotGroup`.

    One row per (image type, feature, spot). Returns a list of dicts.
    """
    from .catalog import feature_key

    rows = []
    # Keep separate geometry and finite-value masks. Missing field samples
    # never reduce the area or turn into zero-field measurements.
    features = []
    for feature in ("whole_spot", "umbra", "penumbra_only"):
        labels = group.label_mask(feature)
        for i, box in enumerate(ndimage.find_objects(labels), 1):
            if box is None:
                continue
            mask = labels[box] == i
            base = (group.roi[0][0] + box[1].start, group.roi[0][1] + box[0].start)
            parent = (
                (group.umbra_parent_ids[i - 1] if i <= len(group.umbra_parent_ids) else None)
                if feature == "umbra"
                else i
            )
            y, x = ndimage.center_of_mass(mask)
            features.append((feature, i, box, mask, (x + base[0], y + base[1]), parent))
    if not features:
        return rows
    from .metrics import enrich, morphology

    shapes = [morphology(group, b, m, c, f, p) for f, _, b, m, c, p in features]
    for obs_type, image in group.images.items():
        values = np.asarray(group.cutout(obs_type).data, dtype=float)
        if values.shape != group.shape:
            raise ValueError(f"{obs_type} cutout does not match mask dimensions")
        _, _, areas = group.grid(obs_type)
        spherical = spherical_grid(image, group.roi[0], group.shape)
        coords = _coordinates(image, [f[4] for f in features])
        background = np.nan
        if obs_type == "continuum":
            quiet = values[~group.whole_spot_mask & np.isfinite(values) & (values > 0)]
            if quiet.size:
                background = np.median(quiet)
        for (feature, i, box, mask, _, parent), point, shape in zip(
            features, coords, shapes, strict=True
        ):
            pixels = int(mask.sum())
            valid = int(np.count_nonzero(np.isfinite(values[box]) & mask))
            row = dict(
                area_method=AREA_METHOD,
                feature_id=feature_key(group.time, group.harpnum, group.noaa, feature, i),
                time=group.time,
                noaa=group.noaa,
                harpnum=group.harpnum,
                feature=feature,
                spot_id=i,
                obs_type=obs_type,
                parent_spot_id=parent,
                quantity="radial_field_estimate"
                if obs_type == "magnetogram"
                else "corrected_continuum",
                unit=str(image.meta.get("bunit") or "unknown").strip(),
                n_pixels=pixels,
                n_valid=valid,
                valid_fraction=valid / pixels,
            )
            row.update(point)
            row.update(spot_area(areas[box], mask))
            row.update({"spherical_" + k: v for k, v in spot_area(spherical[box], mask).items()})
            row.update(spot_statistics(values[box], mask))
            row.update(shape)
            enrich(
                row,
                group,
                values,
                areas,
                box,
                mask,
                background,
                image.rsun_obs.to_value("arcsec"),
                SOLAR_RADIUS_KM**2 * (np.pi / 180) ** 2,
                shape["umbra_count"],
            )
            rows.append(row)
    return rows


def quadrilaterals(lat, lon):
    """Solid angle of each corner quadrilateral in square degrees.

    Split each pixel along its NW-SE diagonal and evaluate the two signed
    spherical excesses. Unit vectors remove the longitude wrap discontinuity.
    """
    lat, lon = np.deg2rad(lat), np.deg2rad(lon)
    xyz = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], axis=-1)
    a, b, c, d = xyz[:-1, :-1], xyz[:-1, 1:], xyz[1:, 1:], xyz[1:, :-1]

    def dot(u, v):
        return np.einsum("...i,...i->...", u, v)

    def triangle(p, q, r):
        return 2 * np.arctan2(dot(p, np.cross(q, r)), 1 + dot(p, q) + dot(q, r) + dot(r, p))

    return np.abs(triangle(a, b, c) + triangle(a, c, d)) * (180 / np.pi) ** 2


def spherical_grid(image, bottom_left, shape):
    """Independent pixel-corner areas. Preserve NaN where any corner is off disk.

    Work in row strips to keep coordinate transformations bounded on large HARPs.
    """
    from astropy import units as u

    ny, nx = shape
    x0, y0 = bottom_left
    areas = np.empty(shape, dtype=float)
    for first in range(0, ny, 128):
        end = min(ny, first + 128)
        y, x = np.mgrid[first : end + 1, : nx + 1]
        corners = image.pixel_to_world(
            (x + x0 - 0.5) * u.pix, (y + y0 - 0.5) * u.pix
        ).heliographic_stonyhurst
        areas[first:end] = quadrilaterals(corners.lat.to_value(u.deg), corners.lon.to_value(u.deg))
    return areas
