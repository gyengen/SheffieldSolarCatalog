"""Portable settings and manuscript drafts for streamed runs."""

import json
import re
from dataclasses import replace
from pathlib import Path

ARTICLE_BIBTEX = """@article{Chen2025Sunspot,
  author = {Chen, Jing and Gyenge, Norbert G. and Jiang, Ye and Erdélyi, Robertus and Liu, Jiajia and Wang, Yimin},
  title = {A Bias-free Deep Learning Approach for Automated Sunspot Segmentation},
  journal = {The Astrophysical Journal},
  year = {2025},
  volume = {980},
  pages = {261},
  doi = {10.3847/1538-4357/adac5e}
}

@article{Wang2026Sunspot,
  author = {Wang, Yimin and Liu, Jiajia and Chen, Jing and Erdélyi, Robertus and Gyenge, Norbert G. and Jiang, Ye},
  title = {A Deep Learning Approach for Automated Total Sunspot Number Estimation},
  journal = {The Astrophysical Journal},
  year = {2026},
  volume = {997},
  pages = {148},
  doi = {10.3847/1538-4357/ae22d6}
}"""


SOFTWARE_AUTHORS_TEXT = (
    "Gyenge, N. G., Chen, J., Wang, Y., Jiang, Y., Liu, J., Lin, C., & Erdélyi, R."
)
SOFTWARE_AUTHORS_BIBTEX = (
    "Gyenge, Norbert G. and Chen, Jing and Wang, Yimin and "
    "Jiang, Ye and Liu, Jiajia and Lin, Chenghua and Erdélyi, Robertus"
)
REPOSITORY_URL = "https://github.com/gyengen/SheffieldSolarCatalog"
CONCEPT_DOI = "10.5281/zenodo.25655550"


def cite(format="text", *, version=None):
    """Return a plain-text or BibTeX software citation for the installed SSC version."""
    from . import __version__

    version = version or __version__
    if not re.fullmatch(r"[A-Za-z0-9.+_-]+", version):
        raise ValueError("Invalid version")
    if format == "text":
        return (
            f"{SOFTWARE_AUTHORS_TEXT} Sheffield Solar Catalog (version {version}) "
            f"[Computer software]. Zenodo. https://doi.org/{CONCEPT_DOI} · {REPOSITORY_URL}"
        )
    if format == "bibtex":
        return (
            "@misc{ssc" + version.replace(".", "") + ",\n"
            "  author = {" + SOFTWARE_AUTHORS_BIBTEX + "},\n"
            "  title = {{Sheffield Solar Catalog}},\n"
            "  version = {" + version + "},\n"
            "  howpublished = {Computer software, version " + version + "},\n"
            "  doi = {" + CONCEPT_DOI + "},\n"
            "  url = {" + REPOSITORY_URL + "}\n}"
        )
    raise ValueError("Choose text or bibtex")


def recipe(settings, *, checkpoint=None):
    # Explicit allowlist. In particular, never serialise local paths or credentials.
    keys = (
        "cadence",
        "formats",
        "columns",
        "include_regions",
        "full_disk",
        "device",
        "quality",
        "style",
        "harp_tolerance_minutes",
        "extrapolation",
    )
    options = {k: settings[k] for k in keys}
    options.update(start=settings["start_utc"], end=settings["end_utc"])
    return dict(
        schema="ssc-plan-1",
        version=settings["version"],
        source_sha256=settings["source_sha256"],
        source=settings["source"],
        synthetic_cases=settings.get("synthetic_cases"),
        options=options,
        checkpoint_sha256=checkpoint,
    )


def save_json(path, data):
    from .progress import _atomic_text

    path = Path(path)
    if path.exists():
        raise FileExistsError("Choose a new configuration filename")
    path.parent.mkdir(parents=True, exist_ok=True)
    with _atomic_text(path) as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
    return path


def load_config(path, *, out_dir="ssc_replay", data_dir="ssc_data", email=None, progress=None):
    """Rebuild a validated plan. Loading performs no downloads or inference."""
    from . import __version__
    from .params import PlotStyle
    from .planning import plan
    from .potential import PotentialField
    from .provenance import source_digest

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != "ssc-plan-1":
        raise ValueError("Expected an SSC configuration")
    if data.get("version") != __version__ or data.get("source_sha256") != source_digest():
        raise ValueError("Configuration requires the original SSC version and sources")
    source = data.get("source")
    if source != "synthetic" and data.get("synthetic_cases") is not None:
        raise ValueError("Synthetic recipes must use generated inputs")
    if source not in ("JSOC", "local", "synthetic"):
        raise ValueError("Unknown observation source")
    opts = data.get("options")
    expected = {
        "start",
        "end",
        "cadence",
        "formats",
        "columns",
        "include_regions",
        "full_disk",
        "device",
        "quality",
        "style",
        "harp_tolerance_minutes",
        "extrapolation",
    }
    if not isinstance(opts, dict) or set(opts) != expected:
        raise ValueError("Missing or unexpected configuration options")
    if opts["style"] is not None and not isinstance(opts["style"], dict):
        raise ValueError("Invalid figure style")
    if opts["style"] is not None:
        opts["style"] = PlotStyle(**opts["style"])
    model = opts["extrapolation"]
    if model is not None and not isinstance(model, dict):
        raise ValueError("Invalid potential-field configuration")
    opts["extrapolation"] = False if model is None else PotentialField(**model)
    digest = data.get("checkpoint_sha256")
    if digest is not None and (
        not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest)
    ):
        raise ValueError("Invalid checkpoint hash")
    from .configuration import settings

    if email is None:
        email = settings()["email"]
    p = plan(
        **opts,
        local=source != "JSOC",
        email=email,
        out_dir=out_dir,
        data_dir=data_dir,
        progress=progress,
        resume=False,
    )
    if source == "synthetic":
        from datetime import timedelta

        from .example import START

        cases = data.get("synthetic_cases")
        if (
            not isinstance(cases, list)
            or not cases
            or any(
                c
                not in (
                    "standard",
                    "missing",
                    "crowded",
                    "quiet",
                    "overlap",
                    "unnumbered",
                    "unsplit",
                )
                for c in cases
            )
            or p._options["start"] != START
            or p._options["end"] != START + timedelta(hours=len(cases))
            or opts["cadence"] != 60
            or opts["device"] != "cpu"
            or opts["full_disk"]
            or opts["quality"] != "flag"
            or opts["harp_tolerance_minutes"] != 12
            or digest is not None
        ):
            raise ValueError("Expected a reproducible synthetic example configuration")
    return replace(p, _synthetic=tuple(cases) if source == "synthetic" else (), _checkpoint=digest)


def methods(summary):
    """Generate a run-wide draft from archived settings and successful coverage."""
    cfg = summary["settings"]
    method = summary["method"]
    counts = summary["coverage"]
    total = sum(counts.values())
    regions = sum(counts.get(k, 0) for k in ("detections", "no_spots"))
    start = cfg["start_utc"]
    when = (
        f"from {start} UTC up to but excluding {cfg['end_utc']} UTC at intervals of {cfg['cadence']} min"
        if cfg["end_utc"]
        else f"at {start} UTC"
    )
    synthetic = cfg["source"] == "synthetic"
    source = (
        "generated synthetic FITS inputs"
        if synthetic
        else (
            "locally archived SDO/HMI data"
            if cfg["source"] == "local"
            else "SDO/HMI data requested from JSOC"
        )
    )
    slot = "slot" if total == 1 else "slots"
    missing = summary["gaps"]
    gap_label = "slot" if missing == 1 else "slots"
    paragraphs = [
        f"We used Sheffield Solar Catalog {cfg['version']} to process {source} {when}. "
        f"The run covered {total} requested sampling {slot} and recorded {missing} incomplete {gap_label}. "
        f"Numbered active regions were processed at {regions} of the requested times. "
        f"The execution status was {summary['execution']}."
    ]
    if synthetic:
        paragraphs.append(
            "This synthetic demonstration used a deterministic intensity threshold for the whole-spot mask. It provides no evidence of trained segmentation accuracy."
        )
    elif regions:
        from .records import SERIES

        paragraphs.append(
            f"The input series were {', '.join(SERIES.values())}. Continuum and magnetic observations were paired by exposure time within the smaller of 60 s and half the sampling interval. The HARP matching tolerance was {cfg['harp_tolerance_minutes']} min. The input quality policy was {cfg['quality']}."
        )
        model = summary.get("model") or {}
        if model.get("checkpoint_sha256"):
            paragraphs.append(
                f"A U-Net based on Chen et al. (2025, doi:10.3847/1538-4357/adac5e) segmented whole spots on limb-darkening-corrected continuum images. Predictions from overlapping {method['tile']} × {method['tile']} pixel tiles were combined by cosine-weighted averaging and retained above {method['threshold_gt']}. The checkpoint SHA-256 was {model['checkpoint_sha256']}."
            )
        else:
            paragraphs.append(
                "The run lacks a recorded checkpoint identity. Verify the segmentation method before publication."
            )
    if regions:
        u = method["umbra"]
        if u.get("screen") == "relative_contrast_v1":
            selection = (
                f"Following the K-means approach of Wang et al. (2026, doi:{u['reference_doi']}), "
                "we minimised two-cluster squared error on finite, unquantised prepared continuum "
                "pixels within each eight-connected whole spot. SSC retained the darker cluster "
                "only when the brighter mean was positive and the difference between the means "
                f"was at least {u['minimum_relative_contrast']:.0%} of the brighter mean. "
                "This relative criterion is specific to SSC."
            )
        else:
            selection = (
                f"We adapted the two-peak screen and K-means method of Wang et al. (2026, doi:{u['reference_doi']}). "
                "Corrected intensities were rounded to 256 levels between zero and the finite positive disk maximum. "
                "Each eight-connected spot required at least two peaks in its zero-padded histogram "
                f"(minimum height {u['peak_height']}, prominence {u['peak_prominence']}, separation {u['peak_distance']} bins). "
                "We minimised two-cluster squared error on eligible foreground pixels and selected the darker cluster."
            )
        paragraphs.append(
            f"Before labelling whole spots, we applied {method['harp']}. {selection} "
            f"We required at least two pixels per component and a contour area greater than {method['contour_area_gt']:g} square pixel. "
            "We retained only whole-spot measurements when the screen failed or no core survived filtering. Independent boundary validation is pending."
        )
        paragraphs.append(
            f"Surface areas were calculated from the spherical Jacobian of the heliographic coordinates using a solar radius of {method['solar_radius_km']:g} km. Line-of-sight fields were converted under a radial-field approximation. Magnetic measurements and other derived diagnostics are experimental. Flux estimates integrated the radial field over the pixel surface areas. HARP totals were kept separate because footprints can overlap."
        )
    detections = summary.get("detections")
    if detections and regions:
        paragraphs.append(
            f"Across HARP observations, the catalogue contains {detections['whole_spots']} "
            f"whole-spot detections, of which {detections['unsplit']} were unsplit. "
            f"The number of retained umbral components is {detections['umbrae']}. "
            "Each HARP and exposure contributes separately, including any overlapping detections."
        )
    cfg_model = cfg.get("extrapolation")
    if cfg_model and regions:
        heights = ", ".join(map(str, cfg_model["heights_mm"]))
        paragraphs.append(
            f"The experimental potential-field model used a zero-padded local Cartesian Fourier solution with 0.5 Mm spacing and retained the uniform vertical mode. Requested heights were {heights} Mm. Profiles were sampled over fixed footprints. Elevated fields are model estimates. The decay index used the logarithmic slope of the mean horizontal field above the photospheric polarity inversion line with reversed sign. Inspect coverage and domain flags before interpreting individual profiles."
        )
    paragraphs.append(
        f"Run ID {summary['run_id']}. Source SHA-256 {cfg['source_sha256']}. The accompanying catalogue manifest records the input inventory, coverage and execution environments."
    )
    return "\n\n".join(paragraphs)


def publish(directory, summary):
    from .progress import _atomic_text
    from .provenance import product

    cfg = summary["settings"]
    payload = recipe(cfg, checkpoint=(summary.get("model") or {}).get("checkpoint_sha256"))
    texts = {
        "METHODS.md": "# Methods draft for the recorded run\n\n" + methods(summary),
        "CITATION.bib": cite("bibtex", version=cfg["version"]) + "\n\n" + ARTICLE_BIBTEX,
        "run_config.json": json.dumps(payload, indent=2, allow_nan=False),
    }
    for name, body in texts.items():
        path = directory / name
        with _atomic_text(path) as stream:
            stream.write(body + "\n")
        summary["files"][name] = product(path)
