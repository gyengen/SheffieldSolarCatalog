"""Fixed, intensity-based umbra separation and contour geometry helpers."""

from __future__ import annotations

import numpy as np
from scipy import ndimage
from scipy.signal import find_peaks
from skimage import measure

MIN_CONTOUR_AREA = 1.0
# Wang et al. (2026), Section 3.3, DOI 10.3847/1538-4357/ae22d6
PEAK_HEIGHT = 10
PEAK_PROMINENCE = 2
PEAK_DISTANCE = 90


def umbra_method():
    """Record both the published screening rule and the SSC implementation choices."""
    return dict(
        method="K-means",
        reference_doi="10.3847/1538-4357/ae22d6",
        clusters=2,
        histogram_bins=256,
        peak_height=PEAK_HEIGHT,
        peak_prominence=PEAK_PROMINENCE,
        peak_distance=PEAK_DISTANCE,
        scaling="round to 8 bits from zero to the positive finite prepared disk maximum",
        endpoints="zero-padded histogram",
        population="finite foreground pixels per retained 8-connected spot, no background",
        solver="global 1D squared-error minimum, lowest threshold on ties",
        umbra="darker cluster intersected with the parent",
        unsplit="retain whole spot only if <2 peaks or no retained core",
        minimum_contour_area_pixels=MIN_CONTOUR_AREA,
        validation="published precedent, independent umbral boundary validation pending",
    )


def polygon_area(x, y):
    return 0.5 * (np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))


def components(mask, min_area=MIN_CONTOUR_AREA):
    """Return display outlines and matching pixel IDs in scan order.

    Trace each bounding box with a background border so even a spot touching
    the cutout edge has a closed contour. The original pixels determine area
    and intensity. Holes stay empty even though only outer lines are plotted.
    """
    labels = measure.label(np.asarray(mask, dtype=bool), connectivity=2)
    ids = np.zeros(labels.shape, dtype=np.int32)
    outlines = []
    for number, box in enumerate(ndimage.find_objects(labels), start=1):
        pixels = labels[box] == number
        if pixels.sum() <= min_area:
            continue
        rings = measure.find_contours(
            np.pad(pixels, 1), 0.5, fully_connected="high", positive_orientation="high"
        )
        # Eight-connected foreground must use the same diagonal convention
        # in marching squares and labelling. Inner rings enclose less area.
        outer = max(rings, key=lambda ring: abs(polygon_area(*ring.T)))
        if abs(polygon_area(*outer.T)) <= min_area:
            continue
        rows, cols = box
        outlines.append(outer[:, ::-1] + [cols.start - 1, rows.start - 1])
        ids[box][pixels] = len(outlines)
    return outlines, ids


def contours_from_mask(mask, min_area=MIN_CONTOUR_AREA):
    return components(mask, min_area)[0]


def umbra_parent_ids(cores, spots):
    """Every connected core is a subset of exactly one whole spot."""
    parents = []
    for core, box in enumerate(ndimage.find_objects(cores), start=1):
        parent = np.unique(spots[box][cores[box] == core])
        if len(parent) != 1 or parent[0] == 0:
            raise ValueError(f"umbra {core} has no unique parent spot")
        parents.append(int(parent[0]))
    return parents


def _two_means(hist):
    """Optimal 1D K-means threshold over occupied grey levels.

    An optimal partition is contiguous in 1D. For each boundary the within-
    cluster sum of squares is sum(x²) - sum_j(sum_j(x)² / n_j). The first
    term is constant. Cumulative counts and moments avoid random starts.
    """
    levels = np.flatnonzero(hist)
    if levels.size < 2:
        raise ValueError("K-means requires two distinct intensities")
    counts = np.asarray(hist[levels], dtype=np.float64)
    n = np.cumsum(counts)
    s = np.cumsum(counts * levels)
    score = s[:-1] ** 2 / n[:-1] + (s[-1] - s[:-1]) ** 2 / (n[-1] - n[:-1])
    return int(levels[score.argmax()])


def disk_maximum(continuum):
    """Use one fixed intensity scale for all HARPs of an observation."""
    data = np.asarray(continuum)
    return float(np.max(data, where=np.isfinite(data), initial=0))


def separate_umbrae(continuum, spots, maximum):
    """Split eligible spot IDs independently, preserving unknown interiors.

    Wang et al. count background with the dark cluster and subtract it. For
    pixel photometry we exclude background from the fit, so changing the
    surrounding crop cannot change either cluster centre at a fixed scale.
    """
    image = np.asarray(continuum)
    if image.shape != spots.shape or image.ndim != 2:
        raise ValueError("continuum and whole_spot_mask must have matching 2D shapes")
    selected = np.zeros(spots.shape, dtype=bool)
    for number, box in enumerate(ndimage.find_objects(spots), 1):
        if box is None or maximum <= 0:
            continue
        valid = (spots[box] == number) & np.isfinite(image[box])
        if valid.sum() < 2 * PEAK_HEIGHT:
            continue
        samples = np.asarray(image[box][valid], dtype=float)
        levels = np.rint(np.clip(samples / maximum, 0, 1) * 255).astype(np.uint8)
        hist = np.bincount(levels, minlength=256)
        # Padding lets a genuine mode at either intensity endpoint qualify.
        peaks, _ = find_peaks(
            np.pad(hist, 1), height=PEAK_HEIGHT, prominence=PEAK_PROMINENCE, distance=PEAK_DISTANCE
        )
        if len(peaks) >= 2:
            selected[box][valid] = levels <= _two_means(hist)
    contours, cores = components(selected)
    parents = umbra_parent_ids(cores, spots)
    unsplit = tuple(sorted(set(range(1, int(spots.max(initial=0)) + 1)) - set(parents)))
    return contours, cores, parents, unsplit


def find_umbrae(continuum, whole_spot_mask):
    """Separate an isolated image using that image as the intensity reference."""
    image = np.asarray(continuum)
    outer = np.asarray(whole_spot_mask, dtype=bool)
    if outer.shape != image.shape or image.ndim != 2:
        raise ValueError("continuum and whole_spot_mask must have matching 2D shapes")
    _, spots = components(outer & np.isfinite(image))
    contours, ids, _, _ = separate_umbrae(image, spots, disk_maximum(image))
    return ids > 0, contours


def polygon_mask(shape, contour):
    vertices = np.column_stack([contour[:, 1], contour[:, 0]])
    return measure.grid_points_in_poly(shape, vertices)
