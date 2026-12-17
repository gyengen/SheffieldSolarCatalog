"""Sheffield Solar Catalog (SSC): automatic sunspot detection for SDO/HMI.

Typical use::

    import ssc

    obs = ssc.download("2014-10-24 12:00", "2014-10-24 18:00",
                       cadence=60, email="you@example.org")
    catalog = ssc.contour(obs)
    catalog.save("results", formats=("sqlite", "png"))

or everything at once with :func:`ssc.run`, which streams to a
:class:`CatalogIndex` by default.

The objects you will meet: :class:`Observation` (one moment: continuum,
magnetogram, HARP patches), :class:`SunspotGroup` (one numbered region with
its contours), :class:`Catalog` (a collection of groups), and the figure
settings object :class:`PlotStyle`.
"""

import logging as _logging

from .analysis import output_columns
from .benchmark import benchmark
from .catalog import Catalog, SunspotGroup
from .configuration import configure
from .dictionary import describe
from .example import example
from .fetch import download, load
from .index import CatalogIndex, open_catalog
from .neural import clear_model_cache
from .observation import HarpPatch, Observation
from .params import PlotStyle
from .pipeline import contour, run
from .planning import check_environment, plan
from .potential import PotentialField
from .publication import cite, load_config
from .verification import self_test

__version__ = "0.2.0.dev13"

__all__ = [
    "Catalog",
    "CatalogIndex",
    "HarpPatch",
    "Observation",
    "PlotStyle",
    "PotentialField",
    "SunspotGroup",
    "__version__",
    "benchmark",
    "check_environment",
    "cite",
    "clear_model_cache",
    "configure",
    "contour",
    "describe",
    "download",
    "enable_logging",
    "example",
    "load",
    "load_config",
    "open_catalog",
    "output_columns",
    "plan",
    "run",
    "self_test",
]

# A library must not configure logging for the application; stay quiet until
# the user asks (see enable_logging).
_logging.getLogger("ssc").addHandler(_logging.NullHandler())


def enable_logging(level="INFO"):
    """Print SSC progress messages (downloads, regions found, warnings)."""
    logger = _logging.getLogger("ssc")
    if not any(isinstance(handler, _logging.StreamHandler) for handler in logger.handlers):
        handler = _logging.StreamHandler()
        handler.setFormatter(
            _logging.Formatter("%(asctime)s %(name)s %(levelname)-7s %(message)s", "%H:%M:%S")
        )
        logger.addHandler(handler)
    logger.setLevel(level)
