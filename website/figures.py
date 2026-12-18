"""Replot the dev15 homepage from the original July 2023 observation, outside CI."""

import hashlib
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from astropy.io import fits
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter

import ssc

TARGET = Path(__file__).parent / "assets"


def disc(path):
    # HMI detector roll 179.93 degrees. Rotate by 180 degrees for display.
    with fits.open(path) as hdus:
        h = hdus[-1]
        p = h.data[:, ::-1].astype(float)
        x, y = [h.header["CRPIX" + k] - 1 for k in ["1", "2"]]
        r = round(h.header["RSUN_OBS"] / h.header["CDELT1"])
    x0, y0 = round(4095 - x), round(y)
    p = np.nan_to_num(p[y0 - r : y0 + r, x0 - r : x0 + r])
    residual = p - gaussian_filter(p, 4)
    p = (p + residual * 1.9) / 51500.0
    p = p.reshape(r, 2, r, 2).mean(axis=(1, 3))
    pal = LinearSegmentedColormap.from_list(
        "solar",
        ["#100905", "#260907", "#6d1700", "#be3604", "#ed620c", "#ff9024", "#ffb749", "#ffe797"],
    )
    plt.imsave(
        TARGET / "disc.jpg",
        np.clip(p, 0, 1),
        cmap=pal,
        vmin=0,
        vmax=1,
        pil_kwargs={"quality": 90, "optimize": True},
    )


def region(c, m, spot, core):
    continuum = LinearSegmentedColormap.from_list(
        "continuum", ["#120f13", "#4f322d", "#ad6441", "#f4b65f", "#ffedb9"]
    )
    field = LinearSegmentedColormap.from_list("field", ["#16449c", "#fff", "#b01e34"])
    for name in ("intensity", "masks", "field"):
        fig = plt.figure(figsize=(8.91, 5.6), dpi=100)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_axis_off()
        if name == "field":
            ax.imshow(m, cmap=field, vmin=-1500, vmax=1500, origin="lower")
        else:
            ax.imshow(c, cmap=continuum, vmin=9000, vmax=54500, origin="lower")
            if name == "masks":
                for mask, color in [(spot, "#04fbf4"), (core, "#ff56ab")]:
                    ax.contour(mask, levels=[0.5], colors=["#111828"], linewidths=2.7)
                    ax.contour(mask, levels=[0.5], colors=[color], linewidths=1.5)
        fig.savefig(TARGET / (name + ".png"), dpi=100)
        plt.close(fig)


def main(root):
    inventory = json.loads((TARGET.parents[1] / "tests/data/hmi-20230701.json").read_text())
    for item in inventory["files"]:
        path = next(root.rglob(item["file"]))
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"Unexpected reference file {path.name}")
    (obs,) = ssc.load(root)
    groups = ssc.contour(obs, strict=True, device="cpu")
    g = next(g for g in groups if g.harpnum == 9729 and g.noaa == 13354)
    (x, y), (xx, yy) = g.roi
    box = np.s_[y : yy + 1, x : xx + 1]
    region(
        g.images["continuum"].data[box],
        g.images["magnetogram"].data[box],
        g.whole_spot_mask,
        g.umbra_mask,
    )
    disc(next(root.rglob("*.continuum.fits")))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
