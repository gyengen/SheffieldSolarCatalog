# 5. Model provenance and checks

This page documents the provenance of the published U-Net weights, environment overrides for offline caches or mirrors, and the optional YOLOv5x HARP coverage check. For installing PyTorch, downloading `unet_model.pth`, and running `ssc doctor`, see [1. Install SSC and model](start/install.md) and [2. Verify installation](start/verify.md).

## Model provenance and overrides

The [release tag](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/models-2026-12-15) identifies the intake date for [unet_model.pth](https://github.com/gyengen/SheffieldSolarCatalog/releases/download/models-2026-12-15/unet_model.pth) (about 128 MB). Both published assets were checked against the registered digests in the [model registry](../ssc/models.json). The training dates, precise paper runs, and evaluation splits remain unconfirmed.

Review the [U-Net licensing and redistribution terms](about/licensing.md#models-and-third-party-code) before sharing the weights.

You can override the default cache and registry using environment variables:

- `SSC_UNET_CHECKPOINT` — point directly to a local `.pth` weights file (for offline or air-gapped machines).
- `SSC_MODEL_CACHE_DIR` — select a different cache directory (default `~/.cache/sheffield-solar-catalog`).
- `SSC_UNET_MODEL_URL` — download from a trusted mirror.
- `SSC_UNET_MODEL_SHA256` — pin a different expected SHA-256 digest (maintainers only).

Unset `SSC_UNET_MODEL_URL` and `SSC_UNET_MODEL_SHA256` to restore the registry defaults, and record any overrides when reporting results.

## Check for groups outside HARP coverage

The optional YOLO integration is subject to separate AGPL-3.0 terms. Review [licensing and reuse](about/licensing.md#models-and-third-party-code) before redistributing the integration or checkpoint.

After running on an observation (for example, `hmi/` from [4. Online example](start/online.md)), verify that `hmi/` contains one `*.continuum.fits`, one `*.magnetogram.fits`, and all corresponding `*.bitmap.fits` files with their original filenames. Save [yolo_model.pt](https://github.com/gyengen/SheffieldSolarCatalog/releases/download/models-2026-12-15/yolo_model.pt) in `ssc-work` and run this optional CPU diagnostic separately using either the terminal or Python. It recomputes the U-Net prediction and leaves all catalogue products untouched.

```bash
python -m ssc.yolo_check hmi --yolo yolo_model.pt --report check.json
```

```python
import ssc
from ssc.yolo_check import check_observation, MissingHarpError

(obs,) = ssc.load("hmi")
try:
    result = check_observation(obs, "yolo_model.pt", report_path="check.json")
except MissingHarpError as error:
    for group in error.report["missing"]:
        print(group["id"], group["box_xyxy"], group["confidence"])
    raise
```

Here `obs` is an existing `ssc.Observation`. A mismatch saves the JSON report before raising `MissingHarpError`. The command exits with status 2; a successful check returns status 0. Input and alignment failures also require attention. Use a distinct report path per exposure.

1. The detector sees the SSC blended whole-spot mask on the corrected continuum. Pixels outside the mask take the mean intensity of finite non-spot disk pixels. The pinned YOLOv5x diagnostic uses 1024-square input, confidence above 0.25 and suppression at IoU above zero.
2. Each detection box uses top-left image coordinates, with exclusive right and bottom bounds. Convert to the north-up array and check for any overlap with aligned HARP members (bitmap codes 33 and 34 in dev10). Unnumbered HARPs count as coverage even though the catalogue processes only numbered HARPs. A box touching even one member pixel passes. Partial misses can therefore go undetected.
3. For a missing group, use the shortest image-plane distance from the box centre to a numbered HARP member pixel. Lower NOAA numbers break exact ties. Sort boxes left to right, then top to bottom. Restart numbering per neighbour and observation. `NOAA1335_yolo_1` means the first unmatched group nearest NOAA 1335. The number is a proximity label only. With no numbered neighbour use `UNKNOWN_yolo_1`.
4. Review the source observation and bitmap completeness before interpreting an alert. An empty HARP set flags every detection. The check cannot reveal spots already lost by the U-Net mask. It neither revises NOAA assignments nor contributes to any total sunspot number.

The HARP check is experimental. Its PyTorch implementation is specific to the supplied YOLOv5x checkpoint. Independent group annotations and equivalence checks against the providers’ runtime are still needed.
