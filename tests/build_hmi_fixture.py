"""Rebuild the historical geometry fixture from a complete 1 July 2023 HMI slot.

Run this script explicitly when reviewing a fixture update. Tests never generate
their own expected inputs. Only numerical pointing data and binary masks are kept.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from ssc import Observation
from ssc.alignment import _aligned_bitmap, verify_pair
from ssc.preprocess import prepare_map
from ssc.verification.acquisition import science_signature

SLOT = "20230701_120000_TAI"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def inputs(root):
    paths = []
    for kind in ("continuum", "magnetogram", "bitmap"):
        matches = sorted(root.rglob(f"*{SLOT}*.{kind}.fits"))
        required = 17 if kind == "bitmap" else 1
        if len(matches) != required:
            raise ValueError(f"Expected {required} {kind} file(s) for {SLOT}, found {len(matches)}")
        paths.extend(matches)
    return paths


def build(root, destination):
    if destination.exists() and any(destination.iterdir()):
        raise FileExistsError("Choose a new directory to avoid replacing the reference fixture.")
    paths = inputs(root)
    obs = Observation.from_files(paths[0], paths[1], paths[2:])
    continuum = prepare_map(obs.continuum, "continuum")
    magnetic = prepare_map(obs.magnetogram, "magnetogram", radial=False)
    verify_pair(continuum, magnetic)
    data = dict(
        slot=SLOT,
        observed_utc=obs.time.isoformat(),
        source="SDO/HMI 45 s continuum, line-of-sight magnetogram and Mharp 720 s bitmaps",
        files=[
            dict(file=path.name, sha256=digest(path), **science_signature(path)) for path in paths
        ],
        shape=list(continuum.data.shape),
        continuum_wcs=dict(continuum.wcs.to_header()),
        magnetogram_wcs=dict(magnetic.wcs.to_header()),
        harps={},
    )
    masks = {}
    for patch in obs.harps:
        lo, hi, bitmap, err = _aligned_bitmap(patch, continuum)
        key = str(patch.harpnum)
        if key in data["harps"]:
            raise ValueError(f"Duplicate HARP {key}")
        data["harps"][key] = dict(
            noaa=patch.noaa, lo=lo.tolist(), hi=hi.tolist(), origin_error_px=err
        )
        if patch.is_numbered:
            finite = np.isfinite(continuum.data[lo[1] : hi[1] + 1, lo[0] : hi[0] + 1])
            # Preserve the original area benchmark, including external code 2.
            # Bit 1 restricts that historical footprint to finite continuum.
            mask = bitmap > 1
            masks[key] = mask.astype(np.uint8) + 2 * (mask & finite).astype(np.uint8)
    if len(masks) != 10:
        raise ValueError("The reference observation must contain ten numbered patches")
    destination.mkdir(parents=True, exist_ok=True)
    array_path = destination / "hmi-20230701.npz"
    np.savez_compressed(array_path, **masks)
    data["masks_sha256"] = digest(array_path)
    (destination / "hmi-20230701.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(args.raw, args.destination)
