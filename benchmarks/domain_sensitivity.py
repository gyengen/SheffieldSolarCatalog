"""Compare central horizontal fields over the same synthetic bipole."""

import json

import numpy as np

from ssc.potential import layers


def compare():
    y, x = np.mgrid[-32:33, -32:33]
    boundary = np.exp(-((x - 6) ** 2 + y * y) / 12) - np.exp(-((x + 6) ** 2 + y * y) / 12)
    heights = [1, 5, 20, 60]
    results = []
    for pad in [0, 32, 96]:
        b = np.pad(boundary, pad)
        center = len(b) // 2
        bh = [
            float(np.hypot(bx[center, center], by[center, center]))
            for bx, by, _ in layers(b, 1, heights)
        ]
        results.append(dict(width_mm=len(b), center_bh_g=bh))
    return dict(heights_mm=heights, spacing_mm=1, domains=results)


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
