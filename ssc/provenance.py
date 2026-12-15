"""Portable run records. Keep credentials, local paths and hostnames private."""

import hashlib
import os
import platform
import sys
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

from . import detect, neural
from .alignment import HARP_MEMBER_CODES
from .measure import AREA_METHOD, COMPARISON_AREA_METHOD, SOLAR_RADIUS_KM
from .preprocess import MODEL_LIMB_CUT

SCHEMA = "2.4"


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def product(path):
    return {"bytes": path.stat().st_size, "sha256": digest(path)}


def source_digest():
    h = hashlib.sha256()
    root = Path(__file__).parent
    for p in sorted([*root.glob("*.py"), root / "models.json"]):
        h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def measurement_status():
    return dict(
        position_and_area="numerically tested, conditional on mask and WCS",
        whole_spot="published U-Net method, SSC checkpoint validation pending",
        umbra_and_penumbra="adapted K-means, independent mask validation pending",
        magnetic="experimental",
        potential_field="experimental",
        other_derived_diagnostics="experimental",
    )


def method():
    return dict(
        area=AREA_METHOD,
        comparison_area=COMPARISON_AREA_METHOD,
        solar_radius_km=SOLAR_RADIUS_KM,
        quality_policy="HMI_flags_v1",
        potential_model=dict(
            method="local_cartesian_fft_v1",
            spacing_mm=0.5,
            dc="retain",
            padding="zero, at least double",
            pil_sigma_mm=1,
            strong_gradient_g_mm=50,
            pil_neighbourhood_mm=15,
            min_mu=0.2,
            minimum_coverage=0.99,
        ),
        feature_quality={
            "near_limb_mu_lt": 0.3,
            "area_disagreement_gt": 0.01,
            "action": "flag only",
        },
        flux="radial field in G times surface area in cm², complete mask required",
        contrast="mean divided by median positive finite nonspot continuum in HARP cutout minus one",
        morphology="four-direction Crofton perimeter and image-plane second moments",
        aggregation="one HARP per NOAA and exposure, whole spots only",
        rotation="SunPy scipy, NaN support",
        limb_cut=MODEL_LIMB_CUT,
        input="min-max grayscale, zero fill only at inference, 8-bit rounding, vertical flip",
        architecture="reference U-Net",
        architecture_sha256=digest(Path(neural.__file__)),
        tile=neural.TILE_SIZE,
        stride=neural.STRIDE,
        overlap=neural.OVERLAP_SIZE,
        merge="cosine_weighted_mean",
        threshold_gt=neural.PROBABILITY_THRESHOLD,
        harp="nearest-neighbour selection of bitmap codes "
        + " and ".join(map(str, HARP_MEMBER_CODES))
        + " in numbered HARPs",
        connectivity=8,
        umbra=detect.umbra_method(),
        measurement_status=measurement_status(),
        contour_area_gt=detect.MIN_CONTOUR_AREA,
    )


def environment():
    versions = {}
    for package in (
        "astropy",
        "sunpy",
        "numpy",
        "scipy",
        "scikit-image",
        "pandas",
        "matplotlib",
        "drms",
        "tqdm",
        "torch",
        "pyarrow",
    ):
        try:
            versions[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            versions[package] = None
    data = dict(
        python=platform.python_version(),
        platform=platform.system(),
        os_release=platform.release(),
        machine=platform.machine(),
        packages=versions,
        precision="FP32 inference",
        threads={
            k: os.getenv(k) for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")
        },
    )
    torch = sys.modules.get("torch")
    if torch and hasattr(torch, "cuda"):
        data.update(
            cuda=torch.version.cuda,
            cudnn=torch.backends.cudnn.version(),
            torch_threads=torch.get_num_threads(),
            deterministic=torch.are_deterministic_algorithms_enabled(),
            cudnn_deterministic=torch.backends.cudnn.deterministic,
            tf32=torch.backends.cudnn.allow_tf32,
        )
        if torch.cuda.is_available():
            data["gpus"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
            import subprocess

            try:
                data["driver"] = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
                    text=True,
                    timeout=4,
                    stderr=subprocess.DEVNULL,
                ).splitlines()
            except (OSError, subprocess.SubprocessError):
                data["driver"] = None
    return data
