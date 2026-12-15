"""Register HMI products in the angular sky plane, using zero-based pixels."""

import numpy as np
from scipy.ndimage import map_coordinates

# Maximum geometric mismatch before reusing the same integer pixel indices.
MAX_OFFSET = 0.5

# HMI BITMAP, Bobra et al. (2014), Table A.2. Both weak and strong
# fields can belong to a patch. Code 2 is strong field outside it.
HARP_MEMBER_CODES = (33, 34)


class AlignmentError(ValueError):
    """The available geometry cannot support a common pixel grid."""


def _project(source, target, xy):
    """Both WCS objects describe HPLN/HPLT in degrees at the observer."""
    for wcs in (source, target):
        if list(wcs.wcs.ctype) != ["HPLN-TAN", "HPLT-TAN"]:
            raise AlignmentError("expected HMI helioprojective TAN axes")
    world = source.all_pix2world(xy, 0)
    pixels = target.all_world2pix(world, 0)
    if not np.isfinite(pixels).all():
        raise AlignmentError("non-finite projected pixel coordinates")
    return pixels


def verify_pair(continuum, magnetogram):
    """Check the corners, edge midpoints and centre of the prepared maps."""
    if continuum.data.shape != magnetogram.data.shape:
        raise AlignmentError("prepared image dimensions differ")
    ny, nx = continuum.data.shape
    xy = np.mgrid[0 : nx - 1 : 3j, 0 : ny - 1 : 3j].reshape(2, -1).T
    mapped = _project(continuum.wcs, magnetogram.wcs, xy)
    error = float(np.linalg.norm(mapped - xy, axis=1).max())
    if error > MAX_OFFSET:
        raise AlignmentError(f"magnetogram offset {error:.4f} px exceeds {MAX_OFFSET} px")
    return error


def _patch_wcs(harp):
    """Translate Mharp ad-hoc CCD coordinates into a local FITS WCS."""
    from astropy.wcs import WCS

    h = harp.geometry
    required = (
        "IMCRPIX1",
        "IMCRPIX2",
        "IMCRVAL1",
        "IMCRVAL2",
        "CDELT1",
        "CDELT2",
        "CRVAL1",
        "CRVAL2",
        "CROTA2",
    )
    if not all(h.get(k) is not None and np.isfinite(h[k]) for k in required):
        raise AlignmentError("missing or invalid HARP pointing metadata")
    # IMCRPIX is one-based in the parent CCD. Mharp CRPIX is the
    # zero-based lower-left CCD offset, unlike ordinary FITS CRPIX.
    w = WCS(naxis=2)
    w.wcs.ctype = ["HPLN-TAN", "HPLT-TAN"]
    w.wcs.crpix = np.array([h["IMCRPIX1"], h["IMCRPIX2"]]) - harp.bottom_left
    w.wcs.crval = np.array([h["IMCRVAL1"], h["IMCRVAL2"]]) / 3600
    angle = np.deg2rad(h["CROTA2"])
    c, s = np.cos(angle), np.sin(angle)
    w.wcs.cd = np.array([[c, -s], [s, c]]) @ np.diag([h["CDELT1"], h["CDELT2"]]) / 3600
    # Patch CRVAL is an independent check on the tangent-plane origin.
    origin = (
        np.linalg.solve(w.wcs.cd, (np.array([h["CRVAL1"], h["CRVAL2"]]) / 3600 - w.wcs.crval))
        + w.wcs.crpix
        - 1
    )
    error = float(np.linalg.norm(origin))
    if not np.isfinite(error) or error > MAX_OFFSET:
        raise AlignmentError(f"inconsistent HARP origin ({error:.4f} px)")
    return w, error


def align_harp(harp, continuum):
    """Return inclusive bounds, the registered membership mask and origin error."""
    lo, hi, bitmap, error = _aligned_bitmap(harp, continuum)
    return lo, hi, np.isin(bitmap, HARP_MEMBER_CODES), error


def _aligned_bitmap(harp, continuum):
    """Inverse sample the categorical bitmap at continuum pixel centres."""
    source, error = _patch_wcs(harp)
    target = continuum.wcs
    size = np.subtract(harp.top_right, harp.bottom_left) + 1
    if tuple(size[::-1]) != harp.bitmap.shape or np.any(size <= 0):
        raise AlignmentError("HARP CRSIZE disagrees with the bitmap")
    width, height = size
    edges = np.array([[0, 0], [width, 0], [0, height], [width, height]]) - 0.5
    corners = _project(source, target, edges)
    limit = np.array(continuum.data.shape[::-1]) - 1
    lo = np.maximum(0, np.ceil(corners.min(0) - 1e-6).astype(int))
    hi = np.minimum(limit, np.floor(corners.max(0) + 1e-6).astype(int))
    if np.any(lo > hi):
        raise AlignmentError("HARP lies outside the prepared continuum")
    y, x = np.mgrid[lo[1] : hi[1] + 1, lo[0] : hi[0] + 1]
    local = _project(target, source, np.column_stack((x.ravel(), y.ravel())))
    # Nearest neighbour preserves discrete activity classes. Never interpolate
    # the category values or extend edge pixels beyond their half-pixel support.
    bitmap = map_coordinates(harp.bitmap, local.T[::-1], order=0, mode="grid-constant", cval=0)
    return lo, hi, bitmap.reshape(x.shape), error
