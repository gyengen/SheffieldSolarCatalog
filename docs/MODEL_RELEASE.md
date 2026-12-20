# 5. Model provenance and checks

This page documents the provenance of the published U-Net weights, environment overrides for offline caches or custom checkpoints, and the optional YOLOv5x HARP coverage diagnostic. For installing PyTorch, downloading `unet_model.pth`, and running `ssc doctor`, see [1. Install SSC and model](start/install.md) and [2. Verify installation](start/verify.md).

## Model provenance and overrides

The [models-2026-12-15 release](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/models-2026-12-15) hosts both the default U-Net segmentation weights ([unet_model.pth](https://github.com/gyengen/SheffieldSolarCatalog/releases/download/models-2026-12-15/unet_model.pth), ~128 MB, BSD-2-Clause) and the optional YOLOv5x HARP-coverage weights ([yolo_model.pt](https://github.com/gyengen/SheffieldSolarCatalog/releases/download/models-2026-12-15/yolo_model.pt), AGPL-3.0). The release tag marks the intake date; both files match their SHA-256 digests pinned in [ssc/models.json](../ssc/models.json). The original training dates, exact paper runs, and evaluation splits remain unconfirmed.

Review [Licensing and reuse](about/licensing.md#models-and-third-party-code) before redistributing model files.

You can override the default U-Net cache, mirror, or checkpoint via environment variables:

| Variable | Effect |
| --- | --- |
| `SSC_UNET_CHECKPOINT` | Point directly to a local `.pth` file (for offline or air-gapped machines). SSC **always** verifies its SHA-256 digest against `ssc/models.json`, so custom or retrained weights also require setting `SSC_UNET_MODEL_SHA256`. |
| `SSC_MODEL_CACHE_DIR` | Change the local model cache directory (default `~/.cache/sheffield-solar-catalog`). |
| `SSC_UNET_MODEL_URL` | Download `unet_model.pth` from a trusted HTTPS mirror. |
| `SSC_UNET_MODEL_SHA256` | Override the expected SHA-256 digest for a custom or mirrored U-Net checkpoint. |

Unset `SSC_UNET_MODEL_URL` and `SSC_UNET_MODEL_SHA256` to restore the registry defaults, and record any overrides when publishing results.

## Optional YOLOv5x HARP coverage check

> **Separate licence:** The optional YOLO integration and `yolo_model.pt` are subject to **AGPL-3.0** terms. Review [Licensing and reuse](about/licensing.md#models-and-third-party-code) before redistributing either component.

This experimental CPU diagnostic checks whether sunspot groups detected by YOLOv5x fall outside the aligned HMI HARP bitmaps. It recomputes the U-Net whole-spot prediction and leaves all catalogue outputs untouched.

Ensure your local observation directory (for example `hmi/` from [4. Online example](start/online.md)) contains one `*.continuum.fits`, one `*.magnetogram.fits`, and all matching `*.bitmap.fits` files with their original JSOC filenames (matched within a fixed 12-minute HARP tolerance). Save `yolo_model.pt` in your working directory (for example `ssc-work`—SSC verifies its pinned SHA-256 digest strictly against `ssc/models.json`) and run from the terminal or Python:

```bash
python -m ssc.yolo_check hmi --yolo yolo_model.pt --report check.json
```

```python
import ssc
from ssc.yolo_check import MissingHarpError, check_observation

(obs,) = ssc.load("hmi")
try:
    result = check_observation(obs, "yolo_model.pt", report_path="check.json")
except MissingHarpError as error:
    for group in error.report["missing"]:
        print(group["id"], group["box_xyxy"], group["confidence"])
    raise
```

Exit codes and errors:

- **`0`** — every detected group overlaps an aligned HARP bitmap.
- **`2`** — one or more detections fall outside HARP coverage (writes `check.json` and raises `MissingHarpError`).
- **`1`** — input, alignment, or SHA-256 verification error.

Use a distinct `--report` path per exposure.

### How the diagnostic matches groups

1. **Input & thresholds:** The detector receives the blended U-Net whole-spot mask on the corrected continuum, filling pixels outside the mask with the rounded mean of the 8-bit quantized non-spot disc pixels. The pinned YOLOv5x model runs at 1024 × 1024 resolution with confidence $> 0.25$ and non-maximum suppression at Intersection over Union ($\text{IoU}) > 0$.
2. **HARP overlap check:** Each bounding box (top-left image coordinates, exclusive right/bottom bounds) is checked in north-up coordinates against aligned HARP member pixels (`codes 33 and 34`). Unnumbered HARPs count as coverage even though SSC catalogues only numbered HARPs. Any single overlapping member pixel passes, so partial misses can go undetected.
3. **Proximity labelling:** Unmatched boxes are assigned to the nearest numbered HARP member pixel by image-plane distance from box centre (lower NOAA numbers break exact ties), sorted left to right then top to bottom (for example `NOAA13354_yolo_1` for the first unmatched group nearest NOAA 13354, or `UNKNOWN_yolo_1` if no numbered HARP exists). This is a proximity label only, not an official NOAA assignment.
4. **Interpretation:** Inspect bitmap completeness before interpreting an alert—an empty HARP set flags every detection. The check cannot recover spots already missed by U-Net and does not modify NOAA assignments or sunspot counts. Independent group annotations and equivalence checks against the upstream runtime remain open.

---

[Explore the Python API →](api/index.md)
