"""``SunspotGroup`` (one numbered region at one time) and ``Catalog``
(a collection of groups, with measuring and saving)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np

from .analysis import Analysis
from .configuration import preferences
from .detect import polygon_mask
from .metrics import EXTRA
from .params import PlotStyle

log = logging.getLogger("ssc")

OBS_CODE = {"continuum": "00", "magnetogram": "01"}
FEATURE_CODE = {"penumbra": "00", "umbra": "01"}


COLUMNS = [
    "spot_key",
    "feature_id",
    "time",
    "noaa",
    "harpnum",
    "obs_type",
    "quantity",
    "unit",
    "n_pixels",
    "n_valid",
    "valid_fraction",
    "feature",
    "spot_id",
    "parent_spot_id",
    "x_arcsec",
    "y_arcsec",
    "r_arcsec",
    "theta_deg",
    "lat_deg",
    "lon_deg",
    "lcm_deg",
    "area_deg2",
    "area_msh",
    "area_km2",
    "spherical_area_deg2",
    "spherical_area_msh",
    "spherical_area_km2",
    "sum",
    "mean",
    "min",
    "max",
    "std",
    "area_method",
] + EXTRA


def feature_key(time, harpnum, noaa, feature, spot_id):
    """The same local feature can be sampled in both observation types."""
    return f"{time.isoformat(timespec='microseconds')}Z/{harpnum}/{noaa}/{feature}/{spot_id}"


@dataclass
class SunspotGroup:
    """One numbered active region at one moment.

    Attributes
    ----------
    noaa : NOAA active-region number (the group's name).
    time : observation time.
    roi : ``(bottom_left, top_right)`` pixel corners of the region in the
        prepared full-disk image.
    penumbra, umbra : lists of ``(N, 2)`` ``(x, y)`` contours in cutout pixel
        coordinates, one per spot. "Penumbra" is the outline of the whole spot.
    umbra_parent_ids : one-based penumbra outline ID for each umbra contour.
        This is the explicit association between independently extracted masks.
    penumbra_mask, umbra_mask : boolean masks of the region cutout.
    pixel_ids : retained component labels, with zero for background.
    images : ``{"continuum": Map, "magnetogram": Map}`` (prepared, full disk).
    """

    noaa: int
    time: datetime
    roi: tuple
    penumbra: list
    umbra: list
    penumbra_mask: np.ndarray = field(repr=False)
    umbra_mask: np.ndarray = field(repr=False)
    images: dict = field(repr=False, default_factory=dict)
    umbra_parent_ids: list = field(default_factory=list)
    pixel_ids: dict = field(default_factory=dict, repr=False)

    harpnum: int = 0
    regional: bool = field(default=False, repr=False)
    probabilities: np.ndarray | None = field(default=None, repr=False)
    overlap: bool = False
    # None preserves historical catalogues that did not record split eligibility.
    unsplit_ids: tuple[int, ...] | None = None
    _grids: dict = field(default_factory=dict, init=False, repr=False)
    _retain_grid: bool = field(default=False, init=False, repr=False)

    @property
    def whole_spot_mask(self):
        return self.penumbra_mask

    @property
    def penumbra_only_mask(self):
        return self.label_mask("penumbra_only") > 0

    def __repr__(self):
        return (
            f"SunspotGroup(NOAA {self.noaa}, {self.time:%Y-%m-%d %H:%M:%S}, "
            f"{len(self.penumbra)} spot outline(s), "
            f"{len(self.umbra)} umbra(e))"
        )

    @property
    def shape(self):
        return self.penumbra_mask.shape

    def cutout(self, obs_type="continuum"):
        """The region cutout of ``obs_type`` as a ``sunpy.map.Map``."""
        from astropy import units as u

        bl, tr = self.roi
        sub = self.images[obs_type].submap(
            bottom_left=np.asarray(bl) * u.pixel, top_right=np.asarray(tr) * u.pixel
        )

        if self.regional and obs_type == "magnetogram":
            from .preprocess import los_to_bz

            return los_to_bz(sub, parent=self.images[obs_type], origin=bl)
        return sub

    def grid(self, obs_type):
        from .measure import heliographic_grid

        if obs_type in self._grids:
            return self._grids[obs_type]
        result = heliographic_grid(self.images[obs_type], *self.roi, self.shape)
        if self._retain_grid:
            self._grids[obs_type] = result
        return result

    def label_mask(self, feature):
        """Integer mask where each spot of ``feature`` has its own id (1, 2...)."""
        if feature == "whole_spot":
            feature = "penumbra"
        if feature == "penumbra_only":
            labels = self.label_mask("whole_spot")
            labels[self.umbra_mask] = 0
            if self.unsplit_ids:
                labels[np.isin(labels, self.unsplit_ids)] = 0
            return labels
        if feature in self.pixel_ids:
            return self.pixel_ids[feature].copy()
        # Compatibility for manually constructed groups with only contours.
        out = np.zeros(self.shape, dtype=np.int32)
        for i, contour in enumerate(getattr(self, feature), start=1):
            out[polygon_mask(self.shape, contour)] = i
        return out

    def measure(self):
        """Measurements of this group as a ``pandas.DataFrame``."""
        import pandas as pd

        from .measure import measure_group

        rows = measure_group(self)
        df = pd.DataFrame(rows)
        if df.empty:
            return pd.DataFrame(columns=COLUMNS)
        df.insert(0, "spot_key", df.feature_id + "/" + df.obs_type)
        return df.reindex(columns=COLUMNS)

    def plot(self, obs_type="continuum", style=None, ax=None):
        """Plot the region with its contours; returns the matplotlib figure."""
        from .plotting import plot_group

        return plot_group(self, obs_type, style or PlotStyle(), ax=ax)


class Catalog(Analysis):
    """A collection of :class:`SunspotGroup` objects plus the settings used.

    Behaves like a read-only list of groups::

        len(catalog); catalog[0]; for group in catalog: ...
        catalog.noaa_numbers; catalog.times
        catalog.select(noaa=12192)

    and can measure and save itself::

        df = catalog.measure()                 # pandas DataFrame
        catalog.save("out/", formats=["csv", "png", "fits"])
    """

    def __init__(self, groups, model_info=None, *, strict=False):
        self.strict = strict
        self.groups = list(groups)
        self.model_info = dict(model_info or {})
        self._table = None

    # -- list-like ---------------------------------------------------------
    def __len__(self):
        return len(self.groups)

    def __iter__(self):
        return iter(self.groups)

    def __getitem__(self, i):
        return self.groups[i]

    def __repr__(self):
        return f"Catalog({len(self)} group(s), NOAA {self.noaa_numbers}, {len(self.times)} time(s))"

    @property
    def noaa_numbers(self):
        return sorted({g.noaa for g in self.groups})

    @property
    def times(self):
        return sorted({g.time for g in self.groups})

    def select(self, noaa=None, time=None) -> Catalog:
        """A new catalogue with only the matching groups."""
        groups = [
            g
            for g in self.groups
            if (noaa is None or g.noaa == noaa) and (time is None or g.time == time)
        ]
        return Catalog(groups, self.model_info, strict=self.strict)

    # -- measuring ---------------------------------------------------------
    def measure(self, force=False):
        """Measure all groups. Returns a ``pandas.DataFrame`` (cached)."""
        import pandas as pd

        if self._table is None or force:
            frames = []
            for g in self.groups:
                try:
                    frames.append(g.measure())
                except Exception:
                    if self.strict:
                        raise
                    log.warning("measuring NOAA %s at %s failed", g.noaa, g.time, exc_info=True)
            frames = [f for f in frames if not f.empty]
            self._table = (
                pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=COLUMNS)
            )
        return self._table

    to_dataframe = measure

    # -- saving ------------------------------------------------------------
    @preferences("out_dir","formats","columns")
    def save(
        self,
        out_dir="ssc_output",
        formats=("csv", "png"),
        style: PlotStyle | None = None,
        full_disk=False,
        columns="basic",
        include_regions=True,
    ):
        """Write results to ``out_dir`` and return the list of files written.

        Parameters
        ----------
        formats : any of ``"csv"``, ``"sqlite"`` (tables) and ``"png"``,
            ``"pdf"``, ``"fits"`` (one file per region and image type).
        style : :class:`PlotStyle` for the figures.
        full_disk : also write a full-disk overview figure per time (png/pdf
            only).
        """
        from . import io

        if isinstance(formats, str):
            formats = (formats,)
        return io.save_catalog(
            self,
            Path(out_dir),
            tuple(formats),
            style or PlotStyle(),
            full_disk,
            columns,
            include_regions,
        )

    def plot_full_disk(self, time=None, obs_type="continuum", style=None):
        """Full-disk overview with every region outlined."""
        from .plotting import plot_full_disk

        if not self.groups:
            raise ValueError("cannot plot an empty catalog")
        groups = self.select(time=time or self.times[0]).groups
        return plot_full_disk(groups, obs_type, style or PlotStyle())
