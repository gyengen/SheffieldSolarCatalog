"""Optional group coverage check on one matched HMI observation."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from .alignment import HARP_MEMBER_CODES, align_harp, verify_pair
from .neural import MODELS, predict_full_disk
from .observation import Observation


class MissingHarpError(RuntimeError):
    """The report retains every candidate, including its original detector box."""

    def __init__(self, report):
        self.report = report
        super().__init__(
            "YOLO groups outside HARP coverage: " + ", ".join(r["id"] for r in report["missing"])
        )


def match_groups(boxes, patches, shape):
    """Convert PNG boxes to array rows and intersect actual HARP membership."""
    height, width = shape
    coverage = np.zeros(shape, bool)
    trees = []
    for noaa, x, y, mask in patches:
        coverage[y : y + mask.shape[0], x : x + mask.shape[1]] |= mask
        if noaa > 0 and mask.any():
            yy, xx = np.nonzero(mask)
            trees.append((int(noaa), cKDTree(np.column_stack([xx + x + 0.5, yy + y + 0.5]))))
    counts = Counter()
    missing = []
    # Spatial order makes numbering independent of confidence ranking.
    for left, top, right, bottom, cls, score in sorted(boxes):
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            raise ValueError("Invalid YOLO box")
        if coverage[height - bottom : height - top, left:right].any():
            continue
        center = ((left + right) / 2, height - (top + bottom) / 2)
        nearest = min(((tree.query(center)[0], n) for n, tree in trees), default=(None, None))[1]
        counts[nearest] += 1
        prefix = f"NOAA{nearest}" if nearest is not None else "UNKNOWN"
        missing.append(
            dict(
                id=f"{prefix}_yolo_{counts[nearest]}",
                nearest_noaa=nearest,
                box_xyxy=[left, top, right, bottom],
                classification=cls,
                confidence=score,
            )
        )
    return dict(groups=len(boxes), missing=missing)


def check_observation(obs, yolo, *, report_path=None):
    """Run independently of catalogue production. Raise after saving the report."""
    from ._yolo import predict_groups
    from .neural import _sha256, ensure_checkpoint

    continuum, field = obs.prepared()
    verify_pair(continuum, field)
    patches = []
    for harp in obs.harps:
        if abs((harp.time - obs.time).total_seconds()) > 720:
            raise ValueError("HARP outside 12 minute matching window")
        lo, _, member, _ = align_harp(harp, continuum)
        patches.append((harp.noaa, *lo, member))
    path = Path(yolo)
    if _sha256(path) != MODELS["yolo"]["sha256"]:
        raise ValueError("YOLO SHA-256 mismatch")
    digest = _sha256(ensure_checkpoint())
    mask, _, _ = predict_full_disk(continuum.data, device="cpu", return_probabilities=False)
    boxes = predict_groups(path, continuum.data, mask)
    report = match_groups(boxes, patches, mask.shape)
    report.update(
        time=obs.time.isoformat(),
        harps=len(patches),
        harp_member_codes=list(HARP_MEMBER_CODES),
        unet_sha256=digest,
        yolo_sha256=MODELS["yolo"]["sha256"],
        boxes=boxes,
    )
    if report_path:
        Path(report_path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    if report["missing"]:
        raise MissingHarpError(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "inputs",
        type=Path,
        help="One observation with continuum, magnetogram and bitmap FITS files",
    )
    parser.add_argument("--yolo", type=Path, required=True)
    parser.add_argument("--report", default="yolo-check.json")
    args = parser.parse_args()
    (cont,) = args.inputs.rglob("*.continuum.fits")
    (mag,) = args.inputs.rglob("*.magnetogram.fits")
    obs = Observation.from_files(cont, mag, sorted(args.inputs.rglob("*.bitmap.fits")))
    try:
        print(json.dumps(check_observation(obs, args.yolo, report_path=args.report), indent=2))
    except MissingHarpError as exc:
        parser.exit(2, f"{exc}. See {args.report}\n")


if __name__ == "__main__":
    main()
