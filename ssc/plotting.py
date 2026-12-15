"""Figures (needs SunPy and Matplotlib)."""

from __future__ import annotations

import logging

import matplotlib.pyplot as plt

log = logging.getLogger("ssc")


def get_cmap(name, fallback="gray"):
    """A Matplotlib colormap by name. SunPy colormaps (e.g. ``yohkohsxtal``)
    are registered on first use; unknown names fall back to ``fallback``."""
    try:
        import sunpy.visualization.colormaps  # noqa: F401  (registers cmaps)
    except ImportError as exc:
        log.debug("SunPy colormaps unavailable: %s", exc)
    try:
        return plt.get_cmap(name)
    except ValueError:
        return plt.get_cmap(fallback)


def _style_for(obs_type, style):
    if obs_type == "continuum":
        return get_cmap(style.continuum_cmap), "k"
    return get_cmap(style.magnetogram_cmap), "w"


def plot_group(group, obs_type, style, ax=None):
    """Region cutout with whole-spot and umbra contours. Returns the figure."""
    from astropy import units as u

    cmap, line_color = _style_for(obs_type, style)
    sub = group.cutout(obs_type)

    if ax is None:
        fig = plt.figure(figsize=style.figsize)
        ax = fig.add_subplot(1, 1, 1, projection=sub)
    else:
        fig = ax.figure
    artist = sub.plot(axes=ax, cmap=cmap)
    ax.grid(False)
    sub.draw_limb(axes=ax, lw=0.5, color=line_color)
    sub.draw_grid(
        axes=ax, grid_spacing=style.grid_spacing * u.deg, color=line_color, annotate=False
    )
    _caption(ax, artist, sub, obs_type, group, style, regional=True)

    for contour in group.penumbra:
        ax.plot(contour[:, 0], contour[:, 1], color=style.penumbra_color, lw=1)
    for contour in group.umbra:
        ax.plot(contour[:, 0], contour[:, 1], color=style.umbra_color, lw=1)

    return fig


def plot_full_disk(groups, obs_type, style):
    """Full-disk image with every region outlined and labelled by NOAA number."""
    from astropy import units as u

    if not groups:
        raise ValueError("no groups to plot")
    cmap, line_color = _style_for(obs_type, style)
    image = groups[0].images[obs_type]

    fig = plt.figure(figsize=style.full_disk_figsize)
    ax = fig.add_subplot(1, 1, 1, projection=image)
    ax.patch.set_facecolor("k")
    artist = image.plot(axes=ax, cmap=cmap)
    ax.grid(False)
    image.draw_limb(axes=ax, lw=0.5, color=line_color)
    image.draw_grid(
        axes=ax, grid_spacing=style.full_disk_grid_spacing * u.deg, color=line_color, annotate=False
    )
    _caption(ax, artist, image, obs_type, groups[0], style, regional=False)

    for g in groups:
        (x0, y0), (x1, y1) = g.roi
        for contour in g.penumbra:
            ax.plot(x0 + contour[:, 0], y0 + contour[:, 1], color=style.penumbra_color, lw=0.1)
        for contour in g.umbra:
            ax.plot(x0 + contour[:, 0], y0 + contour[:, 1], color=style.umbra_color, lw=0.1)
        bl = image.pixel_to_world(x0 * u.pix, y0 * u.pix)
        tr = image.pixel_to_world(x1 * u.pix, y1 * u.pix)
        image.draw_quadrangle(bl, axes=ax, width=tr.Tx - bl.Tx, height=tr.Ty - bl.Ty, lw=0.5)
        ax.annotate(str(g.noaa), xy=(x1, y1), xycoords="data", fontsize=6, color="b")

    return fig


def _caption(ax, artist, image, obs_type, group, style, *, regional):
    """Keep synthetic data, projected field and observed intensity distinguishable."""
    import matplotlib.lines as lines

    synthetic = bool(image.meta.get("synthet"))
    prefix = "Synthetic example" if synthetic else "SDO/HMI"
    area = f"   •   NOAA {group.noaa}   •   HARP {group.harpnum}" if regional else ""
    quantity = "Experimental radial field" if obs_type == "magnetogram" else "Corrected continuum"
    unit = image.meta.get("bunit") or "unit unavailable"
    ax.set_title(f"{prefix}{area}\n{group.time:%Y-%m-%d %H:%M:%S} UTC", fontsize=11, pad=11)
    ax.figure.colorbar(artist, ax=ax, pad=0.045, fraction=0.047, label=f"{quantity} ({unit})")
    if regional:
        keys = [
            lines.Line2D([], [], color=colour, lw=1.8, label=label)
            for colour, label in (
                (style.penumbra_color, "Whole spot"),
                (style.umbra_color, "Umbra"),
            )
        ]
        ax.legend(
            handles=keys,
            loc="upper left",
            ncol=2,
            fontsize=8,
            framealpha=0.88,
            labelcolor="white",
            facecolor="#202735",
            edgecolor="none",
        )
    if style.watermark:
        ax.annotate(
            "SSC",
            xy=(0.975, 0.025),
            xycoords="axes fraction",
            ha="right",
            va="bottom",
            color="white",
            fontsize=8,
            bbox=dict(facecolor="black", edgecolor="none", alpha=0.55, pad=2),
        )
