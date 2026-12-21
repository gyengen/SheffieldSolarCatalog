# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026, Norbert G. Gyenge
# U-Net architecture adapted from Automated Sunspot Segmentation (J. Chen and Y. Wang, BSD-2-Clause).
# See LICENSE and THIRD_PARTY_NOTICES.md for full licence terms.
"""Reference U-Net inference and automatic checkpoint retrieval."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import tempfile
from functools import lru_cache
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np

from .configuration import settings

log = logging.getLogger("ssc")

MODELS = json.loads(Path(__file__).with_name("models.json").read_text(encoding="utf8"))["models"]
UNET = MODELS["unet"]
CHECKPOINT_FILENAME = UNET["filename"]
DEFAULT_CHECKPOINT_URL = UNET["download_url"]


def expected_digest():
    return os.getenv("SSC_UNET_MODEL_SHA256", "").strip() or UNET["sha256"]


INPUT_SHAPE = (4096, 4096)
TILE_SIZE, STRIDE, OVERLAP_SIZE = 1024, 1024, 256
OVERLAP = OVERLAP_SIZE // 2
PROBABILITY_THRESHOLD = 0.5
INPUT_UMBRA_FLOOR_RATIO = 0.25
INPUT_UMBRA_KNEE_RATIO = 0.35


def _checkpoint_path():
    configured = os.environ.get("SSC_UNET_CHECKPOINT")
    if configured:
        return Path(configured).expanduser()
    cache = Path(settings()["model_dir"])
    return cache / CHECKPOINT_FILENAME


@lru_cache(maxsize=8)
def _sha256_cached(path_text, mtime_ns, size):
    digest = hashlib.sha256()
    with Path(path_text).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _sha256(path):
    stat = path.stat()
    return _sha256_cached(str(path.resolve()), stat.st_mtime_ns, stat.st_size)


def ensure_checkpoint():
    """Return the local weights, downloading atomically if absent."""
    path = _checkpoint_path()
    expected = expected_digest()
    if path.is_file():
        if expected and _sha256(path).lower() != expected.lower():
            raise ValueError(f"SHA-256 mismatch for model checkpoint {path}")
        return path

    if settings()["offline"]:
        raise RuntimeError("Offline mode requires a local U-Net checkpoint")
    url = os.environ.get("SSC_UNET_MODEL_URL", DEFAULT_CHECKPOINT_URL).strip()
    if not url or "REPLACE_WITH" in url or "example.com" in url:
        raise RuntimeError(
            "The U-Net checkpoint is missing and no published URL is configured. "
            "Set SSC_UNET_MODEL_URL to the checkpoint download URL, or set "
            "SSC_UNET_CHECKPOINT to a local file. SSC downloads and caches the "
            "checkpoint automatically once a real URL is configured."
        )

    if not url.startswith("https://"):
        raise ValueError("Use an HTTPS checkpoint URL")
    if expected and (
        len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected.lower())
    ):
        raise ValueError("SSC_UNET_MODEL_SHA256 must contain 64 hexadecimal characters")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=path.name + ".", suffix=".part", dir=path.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        log.info("downloading U-Net checkpoint to %s", path)
        request = Request(url, headers={"User-Agent": "SheffieldSolarCatalog"})
        with urlopen(request, timeout=60) as response, temporary.open("wb") as out:
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                out.write(block)
        if temporary.stat().st_size == 0:
            raise ValueError("downloaded U-Net checkpoint is empty")
        if expected and _sha256(temporary).lower() != expected.lower():
            raise ValueError("SHA-256 mismatch for downloaded U-Net checkpoint")
        temporary.replace(path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise OSError(
            "Checkpoint transfer failed. Check the configured URL, network and cache permissions."
        ) from None
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    log.info("cached U-Net checkpoint at %s", path)
    return path


def download_model():
    """Return the local U-Net checkpoint path, downloading and verifying it if missing."""
    return ensure_checkpoint()


@lru_cache(maxsize=1)
def _torch_model_class():
    try:
        import torch
        from torch import nn
        from torch.nn import functional as F
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            'U-Net needs PyTorch; install with python -m pip install "sheffield-solar-catalog[nn]".'
        ) from exc

    class ConvBlock(nn.Module):
        def __init__(self, in_channel, out_channel):
            super().__init__()
            self.layer = nn.Sequential(
                nn.Conv2d(in_channel, out_channel, 3, 1, 1, padding_mode="reflect", bias=False),
                nn.GroupNorm(32, out_channel, eps=1e-5, affine=True),
                nn.Dropout2d(0.3),
                nn.LeakyReLU(),
                nn.Conv2d(out_channel, out_channel, 3, 1, 1, padding_mode="reflect", bias=False),
                nn.GroupNorm(32, out_channel, eps=1e-5, affine=True),
                nn.Dropout2d(0.3),
                nn.LeakyReLU(),
            )

        def forward(self, x):
            return self.layer(x)

    class DownSample(nn.Module):
        def __init__(self, channel):
            super().__init__()
            self.layer = nn.Sequential(
                nn.Conv2d(channel, channel, 3, 2, 1, padding_mode="reflect", bias=False),
                nn.GroupNorm(32, channel, eps=1e-5, affine=True),
                nn.LeakyReLU(),
            )

        def forward(self, x):
            return self.layer(x)

    class UpSample(nn.Module):
        def __init__(self, channel):
            super().__init__()
            self.layer = nn.Conv2d(channel, channel // 2, 1, 1)

        def forward(self, x, feature_map):
            up = F.interpolate(x, scale_factor=2, mode="nearest")
            return torch.cat((self.layer(up), feature_map), dim=1)

    class UNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.c1, self.d1 = ConvBlock(1, 64), DownSample(64)
            self.c2, self.d2 = ConvBlock(64, 128), DownSample(128)
            self.c3, self.d3 = ConvBlock(128, 256), DownSample(256)
            self.c4, self.d4 = ConvBlock(256, 512), DownSample(512)
            self.c5 = ConvBlock(512, 1024)
            self.u1, self.c6 = UpSample(1024), ConvBlock(1024, 512)
            self.u2, self.c7 = UpSample(512), ConvBlock(512, 256)
            self.u3, self.c8 = UpSample(256), ConvBlock(256, 128)
            self.u4, self.c9 = UpSample(128), ConvBlock(128, 64)
            self.out = nn.Conv2d(64, 1, 3, 1, padding=1)
            self.Th = nn.Sigmoid()

        def forward(self, x):
            r1 = self.c1(x)
            r2 = self.c2(self.d1(r1))
            r3 = self.c3(self.d2(r2))
            r4 = self.c4(self.d3(r3))
            r5 = self.c5(self.d4(r4))
            o1 = self.c6(self.u1(r5, r4))
            o2 = self.c7(self.u2(o1, r3))
            o3 = self.c8(self.u3(o2, r2))
            o4 = self.c9(self.u4(o3, r1))
            return self.Th(self.out(o4))

    return torch, UNet


_MODEL_CACHE = {}


def load_model(device="auto"):
    torch, model_class = _torch_model_class()
    resolved = ("cuda" if torch.cuda.is_available() else "cpu") if device == "auto" else str(device)
    if resolved.startswith("cuda") and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is unavailable")
    path = ensure_checkpoint().resolve()
    # Replacing weights in place must invalidate a cached model.
    key = str(path), resolved, _sha256(path)
    if key not in _MODEL_CACHE:
        _MODEL_CACHE.clear()
        model = model_class()
        state = torch.load(path, map_location="cpu", weights_only=True)
        if isinstance(state, dict) and "state_dict" in state:
            state = state["state_dict"]
        elif isinstance(state, dict) and "model_state_dict" in state:
            state = state["model_state_dict"]
        model.load_state_dict(state)
        model.to(resolved).eval()
        _MODEL_CACHE[key] = model
    return _MODEL_CACHE[key], resolved, path


def _normalise(image):
    image = np.asarray(image, dtype=np.float32)
    finite = np.isfinite(image)
    if not finite.any():
        raise ValueError("continuum image has no finite pixels")
    # Lift only deep finite on-disc pixels (< 0.35 I_qs) monotonically into
    # [0.25 I_qs, 0.35 I_qs] on this temporary U-Net input copy so dark umbrae
    # stay separated from the zero-filled off-disc background. Raw continuum
    # values used later for K-means and photometry are not modified.
    adjusted = image.copy()
    qs_median = float(np.median(adjusted[finite]))
    if qs_median > 0.0:
        floor = INPUT_UMBRA_FLOOR_RATIO * qs_median
        knee = INPUT_UMBRA_KNEE_RATIO * qs_median
        dark = finite & (adjusted < knee)
        if dark.any():
            adjusted[dark] = floor + (knee - floor) * np.clip(adjusted[dark], 0.0, knee) / knee
    filled = np.nan_to_num(adjusted, nan=0.0, posinf=0.0, neginf=0.0)
    lo, hi = float(filled.min()), float(filled.max())
    if hi <= lo:
        raise ValueError("continuum image has no usable dynamic range")
    scaled = np.rint(((filled - lo) / (hi - lo)) * 255.0) / 255.0
    # The reference pipeline writes vertically flipped grayscale PNG inputs.
    return np.ascontiguousarray(np.flipud(scaled), dtype=np.float32)


def clear_model_cache():
    """Release retained model references and cached blending plans."""
    _MODEL_CACHE.clear()
    _blend_plan.cache_clear()
    _sha256_cached.cache_clear()


@lru_cache(maxsize=2)
def _blend_plan(shape, tile, stride, overlap, device):
    """Cache separable cosine ramps and the exact FP32 sum of tile weights."""
    torch, _ = _torch_model_class()
    h, w = shape
    half = overlap // 2
    ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, overlap, dtype=np.float32))
    denom = np.zeros(shape, dtype=np.float32)
    tiles = []

    def axis(size):
        for start in range(0, size, stride):
            a, b = max(0, start - half), min(size, start + tile + half)
            weight = np.ones(b - a, dtype=np.float32)
            if a > 0:
                weight[:overlap] = ramp
            if b < size:
                weight[-overlap:] = ramp[::-1]
            yield slice(a, b), weight

    def tensor(a):
        return torch.from_numpy(a).to(device)

    for y, wy in axis(h):
        for x, wx in axis(w):
            denom[y, x] += wy[:, None] * wx[None, :]
            tiles.append((y, x, tensor(wy[:, None]), tensor(wx[None, :])))
    if (denom <= 0).any():
        raise ValueError("incomplete U-Net tile coverage")
    return tiles, tensor(denom)


def _blend(values, model, resolved, accumulator, return_probabilities):
    torch, _ = _torch_model_class()
    with torch.inference_mode():
        tiles, denom = _blend_plan(
            tuple(values.shape), TILE_SIZE, STRIDE, OVERLAP_SIZE, accumulator
        )
        input_tensor = torch.from_numpy(values).to(accumulator)
        scores = torch.zeros_like(input_tensor)
        valid = torch.tensor(True, device=accumulator)
        for y, x, wy, wx in tiles:
            tile = input_tensor[y, x][None, None].to(resolved)
            out = model(tile)[0, 0].to(device=accumulator, dtype=torch.float32)
            if out.shape != tile.shape[-2:]:
                raise ValueError("U-Net tile shape mismatch")
            valid.logical_and_(torch.isfinite(out).all())
            scores[y, x].add_(out * (wy * wx))
        if not valid.item():
            raise ValueError("non-finite U-Net prediction")
        scores.div_(denom)
        mask = (scores > PROBABILITY_THRESHOLD).flip(0).cpu().numpy()
        probabilities = scores.flip(0).cpu().numpy() if return_probabilities else None
        return mask, probabilities


def predict_full_disk(image, *, device="auto", loaded_model=None, return_probabilities=True):
    """Merge FP32 tiles on CUDA when possible, with a low-memory CPU accumulator."""
    torch, _ = _torch_model_class()
    if np.asarray(image).shape != INPUT_SHAPE:
        raise ValueError(f"U-Net expects {INPUT_SHAPE}. Got {np.asarray(image).shape}")
    values = _normalise(image)
    model, resolved, checkpoint = loaded_model or load_model(device)
    target = "cpu"
    if (
        str(resolved).startswith("cuda")
        and torch.cuda.mem_get_info(resolved)[0] > 8 * values.nbytes
    ):
        target = resolved
    retry = False
    try:
        mask, probs = _blend(values, model, resolved, target, return_probabilities)
    except torch.cuda.OutOfMemoryError:
        if target == "cpu":
            raise
        retry = True
    if retry:
        # Release the exception traceback and temporary tensors before retrying.
        _blend_plan.cache_clear()
        torch.cuda.empty_cache()
        target = "cpu"
        mask, probs = _blend(values, model, resolved, target, return_probabilities)
    info = dict(
        architecture="reference U-Net",
        checkpoint=Path(checkpoint).name,
        checkpoint_sha256=_sha256(checkpoint),
        device=str(resolved),
        accumulator=str(target),
        probability_threshold=PROBABILITY_THRESHOLD,
        input_shape=list(INPUT_SHAPE),
        tile_size=TILE_SIZE,
        stride=STRIDE,
        overlap_size=OVERLAP_SIZE,
        tile_blending="cosine_weighted_mean",
        input_umbra_floor="soft_25_35",
        input_umbra_floor_ratio=INPUT_UMBRA_FLOOR_RATIO,
        input_umbra_knee_ratio=INPUT_UMBRA_KNEE_RATIO,
    )
    return mask, probs, info
