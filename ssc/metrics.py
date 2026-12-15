"""Per-mask diagnostics. Image-plane shapes and surface quantities are distinct."""

import numpy as np
from scipy.ndimage import binary_erosion
from skimage.measure import perimeter_crofton

FLUX = ["positive_flux_mx", "negative_flux_mx", "signed_flux_mx", "unsigned_flux_mx"]
SHAPE = [
    "diameter_km",
    "perimeter_px",
    "circularity",
    "eccentricity",
    "orientation_deg",
    "x_px",
    "y_px",
    "umbra_count",
    "umbra_fraction",
]
QUALITY = [
    "mu",
    "limb_distance_arcsec",
    "touches_boundary",
    "has_umbra",
    "area_disagreement",
    "nn_mean_probability",
    "nn_boundary_probability",
    "quality_flags",
]
FIELD = FLUX + [
    "flux_valid_fraction",
    "magnetic_x_px",
    "magnetic_y_px",
    "flux_imbalance",
    "centroid_offset_px",
    "boundary_field_g",
    "field_skewness",
    "field_excess_kurtosis",
]
SHAPE += ["solidity", "convexity", "boundary_box_dimension"]
EXTRA = (
    FIELD
    + SHAPE
    + QUALITY
    + [
        "background_intensity",
        "intensity_contrast",
        "boundary_intensity",
        "intensity_skewness",
        "intensity_excess_kurtosis",
    ]
)


def magnetic(field, area, mask, origin, unit):
    """Integrate G over cm². Never treat missing magnetic samples as zero."""
    ok = mask & np.isfinite(area) & (area > 0) & np.isfinite(field)
    result = dict.fromkeys([*FLUX, "flux_valid_fraction", "magnetic_x_px", "magnetic_y_px"], np.nan)
    total = area[mask].sum()
    if (
        not np.isfinite(total)
        or total <= 0
        or unit.lower() not in {"g", "gauss", "mx/cm^2", "mx/cm2"}
    ):
        return result
    result["flux_valid_fraction"] = area[ok].sum() / total
    if not np.array_equal(ok, mask):
        return result
    flux = field[ok] * area[ok] * 1e10
    pos = flux[flux > 0].sum()
    neg = flux[flux < 0].sum()
    result.update(zip(FLUX, [pos, neg, pos + neg, pos - neg], strict=True))
    if pos > neg:
        y, x = np.nonzero(ok)
        result.update(
            magnetic_x_px=origin[0] + np.average(x, weights=abs(flux)),
            magnetic_y_px=origin[1] + np.average(y, weights=abs(flux)),
        )
    return result


def boundary_dimension(mask):
    """Box-counting slope on a fixed dyadic grid. Small masks have too few scales."""
    if min(mask.shape) < 16:
        return np.nan
    edge = mask & ~binary_erosion(mask)
    y, x = np.nonzero(edge)
    scales = 2 ** np.arange(int(np.log2(min(mask.shape) // 2)) + 1)
    counts = [np.unique((y // s) * mask.shape[1] + x // s).size for s in scales]
    return -np.polyfit(np.log(scales), np.log(counts), 1)[0]


def morphology(group, box, mask, centre, feature, parent):
    y, x = np.nonzero(mask)
    # Eigenvectors of the pixel-centre covariance in image coordinates.
    z = np.stack((x - x.mean(), y - y.mean()))
    vals, vec = np.linalg.eigh(z @ z.T / len(x))
    from skimage.morphology import convex_hull_image

    hull = convex_hull_image(mask)
    perimeter = perimeter_crofton(mask, directions=4)
    count = group.umbra_parent_ids.count(parent)
    result = dict(
        x_px=centre[0],
        y_px=centre[1],
        perimeter_px=perimeter,
        solidity=len(x) / hull.sum(),
        convexity=perimeter_crofton(hull, directions=4) / perimeter,
        boundary_box_dimension=boundary_dimension(mask),
        circularity=4 * np.pi * len(x) / perimeter**2,
        eccentricity=np.sqrt(1 - np.clip(vals[0] / vals[1], 0, 1)) if vals[1] > 0 else np.nan,
        orientation_deg=np.degrees(np.arctan2(*vec[::-1, 1])) % 180
        if not np.isclose(*vals)
        else np.nan,
        touches_boundary=int(
            any(s.start == 0 or s.stop == n for s, n in zip(box, group.shape, strict=True))
        ),
        has_umbra=int(count > 0),
        umbra_count=count,
    )
    if group.probabilities is not None:
        p = group.probabilities[box]
        result.update(
            nn_mean_probability=p[mask].mean(),
            nn_boundary_probability=p[mask & ~binary_erosion(mask)].mean(),
        )
    return result


def enrich(row, group, values, areas, box, mask, background, radius, km2_factor, core_count):
    a = row["area_km2"]
    ref = row["spherical_area_km2"]
    row["diameter_km"] = 2 * np.sqrt(a / np.pi)
    row["area_disagreement"] = abs(a / ref - 1) if ref > 0 else np.nan
    row["limb_distance_arcsec"] = radius - row["r_arcsec"]
    flags = []
    if row["touches_boundary"]:
        flags.append("cutout_edge")
    if group.overlap:
        flags.append("overlapping_harp")
    if not np.isfinite(row["mu"]) or row["mu"] < 0.3:
        flags.append("near_limb")
    if not np.isfinite(row["area_disagreement"]):
        flags.append("missing_geometry")
    elif row["area_disagreement"] > 0.01:
        flags.append("area_mismatch")
    if row["valid_fraction"] < 1:
        flags.append("missing_samples")
    if row["feature"] == "whole_spot":
        unresolved = row["spot_id"] in (group.unsplit_ids or ())
        if unresolved:
            flags.append("unsplit")
        elif not core_count:
            flags.append("no_umbra")
        if a > 0 and not unresolved:
            row["umbra_fraction"] = areas[box][mask & group.umbra_mask[box]].sum() * km2_factor / a
    # Only include umbral pixels with a neighbouring penumbral pixel.
    # A crop boundary or a direct transition to quiet Sun is excluded.
    magnetic_row = row["obs_type"] == "magnetogram"
    if row["feature"] == "umbra":
        from scipy.ndimage import binary_dilation

        y, x = box
        outer = (slice(max(y.start - 1, 0), y.stop + 1), slice(max(x.start - 1, 0), x.stop + 1))
        ring = binary_dilation(group.whole_spot_mask[outer] & ~group.umbra_mask[outer])
        i, j = y.start - outer[0].start, x.start - outer[1].start
        edge = mask & ring[i : i + mask.shape[0], j : j + mask.shape[1]]
        samples = values[box][edge & np.isfinite(values[box])]
        if samples.size and not magnetic_row:
            row["boundary_intensity"] = samples.mean()
        if (
            samples.size
            and magnetic_row
            and row["unit"].lower() in {"g", "gauss", "mx/cm2", "mx/cm^2"}
        ):
            row["boundary_field_g"] = abs(samples).mean()
    if magnetic_row:
        origin = (group.roi[0][0] + box[1].start, group.roi[0][1] + box[0].start)
        row.update(magnetic(values[box], areas[box] * km2_factor, mask, origin, row["unit"]))
        if not np.isfinite(row["unsigned_flux_mx"]):
            flags.append("flux_unavailable")
    else:
        row["background_intensity"] = background
        if background > 0:
            row["intensity_contrast"] = row["mean"] / background - 1
        else:
            flags.append("no_background")
    if magnetic_row and row["unsigned_flux_mx"] > 0:
        row["flux_imbalance"] = row["signed_flux_mx"] / row["unsigned_flux_mx"]
        row["centroid_offset_px"] = np.hypot(
            row["magnetic_x_px"] - row["x_px"], row["magnetic_y_px"] - row["y_px"]
        )
    if row["std"] > 0 and row["n_valid"] >= 4:
        samples = values[box][mask & np.isfinite(values[box])]
        normalized = (samples - row["mean"]) / row["std"]
        prefix = "field" if magnetic_row else "intensity"
        row[prefix + "_skewness"] = np.mean(normalized**3)
        row[prefix + "_excess_kurtosis"] = np.mean(normalized**4) - 3
    row["quality_flags"] = "|".join(flags) or "ok"
