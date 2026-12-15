"""Independent diagnostics. Compare independent algorithms without changing production settings."""

from __future__ import annotations

import numpy as np

from . import detect
from .measure import AREA_METHOD, COMPARISON_AREA_METHOD, heliographic_grid, spherical_grid


def compare_area(image, bottom_left, shape):
    """Compare areas on exactly the same finite pixels of a rectangular test patch.

    The gradient product is reproduced only here to quantify the dev4 bias.
    Positive relative differences mean larger areas than the corner reference.
    """
    ny, nx = shape
    x0, y0 = bottom_left
    top = (x0 + nx - 1, y0 + ny - 1)
    lat, lon, jacobian = heliographic_grid(image, bottom_left, top, shape)
    reference = spherical_grid(image, bottom_left, shape)
    valid = np.isfinite(jacobian) & np.isfinite(reference) & (reference > 0)
    if not valid.any():
        raise ValueError("No shared finite surface pixels")
    total = float(reference[valid].sum())
    measured = float(jacobian[valid].sum())
    result = dict(
        bottom_left_px=[int(x0), int(y0)],
        latitude=float(np.median(lat[valid])),
        longitude=float(np.median(lon[valid])),
        valid_pixels=int(valid.sum()),
        total_pixels=int(valid.size),
        area_method=AREA_METHOD,
        comparison_area_method=COMPARISON_AREA_METHOD,
        jacobian_deg2=measured,
        spherical_deg2=total,
        relative_difference=measured / total - 1,
        max_pixel_relative_error=float(np.max(np.abs(jacobian[valid] / reference[valid] - 1))),
    )
    if min(shape) > 1:
        legacy = np.abs(np.gradient(lat, axis=0) * np.gradient(lon, axis=1))
        if np.isfinite(legacy[valid]).all():
            old = float(legacy[valid].sum())
            result.update(gradient_deg2=old, legacy_relative_difference=old / total - 1)
    return result


def compare_masks(actual, reference):
    """Measure both overlap and changes in component count, including empty masks."""
    a, b = np.asarray(actual), np.asarray(reference)
    if any(not np.isin(m, [0, 1]).all() for m in (a, b)):
        raise ValueError("Expected binary masks without missing or unlabelled pixels")
    a, b = a.astype(bool, copy=False), b.astype(bool, copy=False)
    if a.shape != b.shape:
        raise ValueError("Mask shapes differ")
    if a.ndim != 2:
        raise ValueError("Expected 2D reference masks")
    intersection = int((a & b).sum())
    union = int((a | b).sum())
    n, m = int(a.sum()), int(b.sum())
    return dict(
        iou=intersection / union if union else 1.0,
        dice=2 * intersection / (n + m) if union else 1.0,
        precision=intersection / n if n else None,
        recall=intersection / m if m else None,
        false_positive_pixels=n - intersection,
        false_negative_pixels=m - intersection,
        changed_pixels=int((a ^ b).sum()),
        actual_components=len(detect.components(a)[0]),
        reference_components=len(detect.components(b)[0]),
    )


# Frozen dev7 comparator, kept out of production segmentation.
UMBRA_SIGMA = 1.0
SNAKE_ITERATIONS = 100
SNAKE_SMOOTHING = 0
SNAKE_LAMBDA1 = 1.0
SNAKE_LAMBDA2 = 1.0


def scale_continuum(image):
    """Scale to 0-100 with dark pixels high, as in the original SSC."""
    image = np.asarray(image, dtype=float)
    lo, hi = np.nanmin(image), np.nanmax(image)
    if not np.isfinite(lo) or not np.isfinite(hi) or hi == lo:
        raise ValueError("continuum cutout has no usable dynamic range")
    return (1.0 - (image - lo) / (hi - lo)) * 100.0


def _legacy_morph(continuum, whole_spot_mask):
    """Find the umbra with fixed MSnakes settings inside the U-Net mask."""
    from . import _morphsnakes

    image = np.asarray(continuum, dtype=float)
    outer = np.asarray(whole_spot_mask, dtype=bool)
    if image.shape != outer.shape:
        raise ValueError("continuum and whole_spot_mask must have matching shapes")
    empty = np.zeros(image.shape, dtype=bool)
    outer = outer & np.isfinite(image)
    if not outer.any() or np.ptp(image[outer]) == 0:
        return empty
    # One threshold per HARP, pooled across all retained spots.
    inner = scale_continuum(np.where(outer, image, np.nan))
    threshold = float(np.nanmean(inner) + UMBRA_SIGMA * np.nanstd(inner))
    filled = np.where(np.isfinite(inner), inner, threshold)
    initial = (filled > threshold) & outer
    if not initial.any():
        return empty
    if initial.all():
        umbra = initial
    else:
        umbra = _morphsnakes.evolve(
            filled,
            initial,
            iterations=SNAKE_ITERATIONS,
            smoothing=SNAKE_SMOOTHING,
            lambda1=SNAKE_LAMBDA1,
            lambda2=SNAKE_LAMBDA2,
        )
    umbra &= outer
    return umbra


def compare_umbrae(group, reference=None):
    """Report agreement with dev7 or registered, independent umbral annotations.

    The legacy segmentation is a comparator, never a ground truth or fallback.
    """
    outer = group.whole_spot_mask
    data = group.cutout("continuum").data
    old = _legacy_morph(data, outer)
    previous = detect.components(old)[1] > 0
    results = {"legacy_morphacwe": compare_masks(group.umbra_mask, previous)}
    if reference is not None:
        results["reference"] = compare_masks(group.umbra_mask, reference)
        results["legacy_vs_reference"] = compare_masks(previous, reference)
    return results
