"""Fixed, intensity-based umbra separation and contour geometry helpers."""

from __future__ import annotations

import numpy as np
from scipy import ndimage
from skimage import measure

MIN_CONTOUR_AREA = 1.0
MIN_RELATIVE_CONTRAST = 0.15


def umbra_method():
    """Record SSC-specific contrast selection separately from the K-means precedent."""
    return dict(
        method="K-means",
        reference_doi="10.3847/1538-4357/ae22d6",
        clusters=2,
        screen="relative_contrast_v1",
        minimum_relative_contrast=MIN_RELATIVE_CONTRAST,
        contrast="(bright_mean - dark_mean) / bright_mean, positive bright mean required",
        intensity="prepared continuum without quantisation",
        population="finite foreground pixels per retained 8-connected spot, no background",
        solver="global 1D squared-error minimum, lowest threshold on ties",
        umbra="darker cluster intersected with the parent",
        unsplit="retain whole spot only if invalid fit, insufficient contrast or no retained core",
        minimum_contour_area_pixels=MIN_CONTOUR_AREA,
        validation="independent umbral boundary validation pending",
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


def fill_dark_holes(mask, continuum, *, allowed=None):
    """Fill enclosed dark dropouts inside detected spots without filling bright quiet-Sun pockets.

    Large, very dark umbral cores can resemble zero-filled off-disc background
    to the U-Net, leaving an enclosed hole inside the whole-spot mask. Each
    4-connected interior hole (the topological dual of 8-connected spots) is
    filled over eligible finite pixels when its median continuum intensity is
    no brighter than the median of the immediately surrounding detected pixels.
    """
    mask = np.asarray(mask, dtype=bool)
    image = np.asarray(continuum, dtype=float)
    if mask.shape != image.shape or mask.ndim != 2:
        raise ValueError("mask and continuum must have matching 2D shapes")
    if allowed is None:
        eligible = np.isfinite(image)
    else:
        eligible = np.asarray(allowed, dtype=bool) & np.isfinite(image)
        if eligible.shape != mask.shape:
            raise ValueError("allowed and mask must have matching 2D shapes")
    enclosed = ndimage.binary_fill_holes(mask) & ~mask
    if not enclosed.any():
        return mask.copy()
    result = mask.copy()
    labels, _ = ndimage.label(enclosed)  # 4-connected dual of 8-connected spots
    ny, nx = mask.shape
    for hole_id, box in enumerate(ndimage.find_objects(labels), start=1):
        if box is None:
            continue
        hole = labels[box] == hole_id
        candidates = hole & eligible[box]
        if not candidates.any():
            continue
        y0, y1 = max(0, box[0].start - 1), min(ny, box[0].stop + 1)
        x0, x1 = max(0, box[1].start - 1), min(nx, box[1].stop + 1)
        outer = (slice(y0, y1), slice(x0, x1))
        padded = np.zeros((y1 - y0, x1 - x0), dtype=bool)
        padded[box[0].start - y0 : box[0].stop - y0, box[1].start - x0 : box[1].stop - x0] = hole
        ring = ndimage.binary_dilation(padded) & mask[outer] & np.isfinite(image[outer])
        if not ring.any():
            continue
        if np.median(image[box][candidates]) <= np.median(image[outer][ring]):
            result[box][candidates] = True
    return result


def umbra_parent_ids(cores, spots):
    """Every connected core is a subset of exactly one whole spot."""
    parents = []
    for core, box in enumerate(ndimage.find_objects(cores), start=1):
        parent = np.unique(spots[box][cores[box] == core])
        if len(parent) != 1 or parent[0] == 0:
            raise ValueError(f"umbra {core} has no unique parent spot")
        parents.append(int(parent[0]))
    return parents


def _two_means(samples):
    """Return the last dark intensity at the global two-means minimum.

    A 1D optimum splits sorted values between distinct levels. Minimising
    within-cluster squared error maximises the sum of squared cluster sums
    divided by their counts. The first maximum breaks ties deterministically.
    """
    values = np.sort(np.asarray(samples, dtype=float))
    cuts = np.flatnonzero(np.diff(values) > 0)
    if not cuts.size:
        raise ValueError("K-means requires two distinct intensities")
    sums = values.cumsum()
    n = cuts + 1
    score = sums[cuts] ** 2 / n + (sums[-1] - sums[cuts]) ** 2 / (values.size - n)
    return values[cuts[score.argmax()]]


def disk_maximum(continuum):
    """Record the prepared disk maximum for observation diagnostics."""
    data = np.asarray(continuum)
    return float(np.max(data, where=np.isfinite(data), initial=0))


def separate_umbrae(continuum, spots, maximum=None):
    """Fit each parent independently. The former disk maximum argument is ignored."""
    image = np.asarray(continuum)
    if image.shape != spots.shape or image.ndim != 2:
        raise ValueError("continuum and whole_spot_mask must have matching 2D shapes")
    selected = np.zeros(spots.shape, dtype=bool)
    for number, box in enumerate(ndimage.find_objects(spots), 1):
        if box is None:
            continue
        valid = (spots[box] == number) & np.isfinite(image[box])
        samples = np.asarray(image[box][valid], dtype=float)
        if samples.size < 2 or samples.min() == samples.max():
            continue
        dark = samples <= _two_means(samples)
        bright_mean = samples[~dark].mean()
        if bright_mean <= 0:
            continue
        contrast = (bright_mean - samples[dark].mean()) / bright_mean
        if contrast >= MIN_RELATIVE_CONTRAST:
            selected[box][valid] = dark
    contours, cores = components(selected)
    parents = umbra_parent_ids(cores, spots)
    unsplit = tuple(sorted(set(range(1, int(spots.max(initial=0)) + 1)) - set(parents)))
    return contours, cores, parents, unsplit


def find_umbrae(continuum, whole_spot_mask):
    """Separate umbrae using the brighter cluster in each spot as its reference."""
    image = np.asarray(continuum)
    outer = np.asarray(whole_spot_mask, dtype=bool)
    if outer.shape != image.shape or image.ndim != 2:
        raise ValueError("continuum and whole_spot_mask must have matching 2D shapes")
    _, spots = components(outer & np.isfinite(image))
    contours, ids, _, _ = separate_umbrae(image, spots)
    return ids > 0, contours


def polygon_mask(shape, contour):
    vertices = np.column_stack([contour[:, 1], contour[:, 0]])
    return measure.grid_points_in_poly(shape, vertices)
