"""Compare area estimates and regional and global field conversion on a directory with a single HMI slot."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
from astropy import units as u

from ssc import Observation
from ssc.alignment import align_harp, verify_pair
from ssc.preprocess import los_to_bz, prepare_map
from ssc.validation import compare_area


def check(root):
    obs = Observation.from_files(
        next(root.rglob("*.continuum.fits")),
        next(root.rglob("*.magnetogram.fits")),
        sorted(root.rglob("*.bitmap.fits")),
    )
    image = prepare_map(obs.continuum, "continuum")
    m = prepare_map(obs.magnetogram, "magnetogram", radial=False)
    areas = [
        compare_area(image, xy, (32, 32))
        for xy in ((2032, 2032), (2032, 3032), (3032, 3032), (2032, 3760), (3760, 2032))
    ]
    # A second check on real numbered HARP footprints, restricted to the
    # pipeline's finite continuum domain. No trained segmentation is needed.
    from ssc.measure import heliographic_grid, spherical_grid

    footprint_areas = []
    t = time.perf_counter()
    bz = los_to_bz(m)
    elapsed = time.perf_counter() - t
    diffs = []
    patches = []
    elapsed2 = 0.0
    for h in obs.harps:
        if not h.is_numbered:
            continue
        a, b, mask, _ = align_harp(h, image)
        _, _, primary = heliographic_grid(image, a, b, mask.shape)
        corners = spherical_grid(image, a, mask.shape)
        domain = mask & np.isfinite(image.data[a[1] : b[1] + 1, a[0] : b[0] + 1])
        valid = domain & np.isfinite(primary) & np.isfinite(corners) & (corners > 0)
        if valid.any():
            footprint_areas.append(
                dict(
                    harpnum=h.harpnum,
                    eligible_pixels=int(domain.sum()),
                    valid_pixels=int(valid.sum()),
                    relative_difference=float(primary[valid].sum() / corners[valid].sum() - 1),
                    max_pixel_relative_error=float(
                        np.max(np.abs(primary[valid] / corners[valid] - 1))
                    ),
                )
            )
        sub = m.submap(a * u.pix, top_right=b * u.pix)
        expected = bz.data[a[1] : b[1] + 1, a[0] : b[0] + 1]
        t = time.perf_counter()
        proposed = los_to_bz(sub, parent=m, origin=a).data
        elapsed2 += time.perf_counter() - t
        np.testing.assert_allclose(proposed, expected, atol=1e-7, rtol=1e-9, equal_nan=True)
        diffs.append(float(np.nanmax(np.abs(proposed - expected))))
        patches.append((a, b, mask))
    shared = []
    for i, (a, b, mask) in enumerate(patches):
        for c, d, mask2 in patches[:i]:
            x, y = np.maximum(a, c)
            r, s = np.minimum(b, d)
            if x <= r and y <= s:
                shared.append(
                    int(
                        (
                            mask[y - a[1] : s - a[1] + 1, x - a[0] : r - a[0] + 1]
                            & mask2[y - c[1] : s - c[1] + 1, x - c[0] : r - c[0] + 1]
                        ).sum()
                    )
                )
    return dict(
        observed_utc=obs.time.isoformat(),
        areas=areas,
        numbered_harp_areas=footprint_areas,
        alignment=verify_pair(image, m),
        shared_bitmap_pixels=shared,
        full_seconds=elapsed,
        regional_seconds=elapsed2,
        max_abs_G=diffs,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(check(parser.parse_args().root), indent=2))
