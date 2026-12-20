"""Presentation settings; scientific segmentation settings remain fixed."""

from dataclasses import dataclass, fields, replace


@dataclass(frozen=True)
class PlotStyle:
    """Figure layout, resolution, colour, and watermark settings."""

    figsize: tuple = (8, 6)
    grid_spacing: float = 5.0
    png_dpi: int = 100
    pdf_dpi: int = 600
    penumbra_color: str = "b"
    umbra_color: str = "w"
    continuum_cmap: str = "yohkohsxtal"
    magnetogram_cmap: str = "Greys"
    full_disk_figsize: tuple = (6, 6)
    full_disk_dpi: int = 300
    full_disk_grid_spacing: float = 15.0
    watermark: bool = True

    def replace(self, **changes):
        """Return a new `PlotStyle` with the specified fields overridden."""
        valid = {item.name for item in fields(self)}
        unknown = sorted(set(changes) - valid)
        if unknown:
            raise TypeError(f"unknown PlotStyle setting(s): {unknown}")
        return replace(self, **changes)
