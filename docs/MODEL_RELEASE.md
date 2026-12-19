# Prepare the U-Net model

The [offline example](start/index.md) uses a generated image. To find whole spots on real HMI images, SSC needs PyTorch and a file containing the trained U-Net weights. The standard workflow uses K-means for the darker cores. It needs only the U-Net checkpoint.

## 1. Install the neural dependencies

In the same activated terminal, install the neural extra. This works from the tutorial folder without a local Git checkout.

```bash
python -m pip install "sheffield-solar-catalog[nn] @ git+https://github.com/gyengen/SheffieldSolarCatalog.git@master"
python -c "import torch; print(torch.__version__)"
```

If you installed a specific commit, use that same commit in place of `master`. Developers working from the repository root can use `python -m pip install ".[nn]"` instead.

## 2. Choose how to obtain the weights

J. Chen and Y. Wang hold the rights to the U-Net implementation and weights. Redistribution of the implementation and weights under BSD-2-Clause is confirmed. Review the [model terms](about/licensing.md#models-and-third-party-code) before sharing the files.

**Automatic download.** With network access, the first real inference can fetch [unet_model.pth](https://github.com/gyengen/SheffieldSolarCatalog/releases/download/models-2026-12-15/unet_model.pth) (about 128 MB). SSC checks its SHA-256 digest before adding it to the model cache. The default folder is `~/.cache/sheffield-solar-catalog`. You can continue to step 3 without downloading the file manually.

**Existing file or offline processing.** Download the checkpoint in advance or copy the verified file to this computer. Put it in `ssc-work` and set the following variable in the terminal where you will run SSC.

**Linux or macOS**

```bash
export SSC_UNET_CHECKPOINT="$PWD/unet_model.pth"
```

**Windows PowerShell**

```powershell
$env:SSC_UNET_CHECKPOINT = (Resolve-Path .\unet_model.pth).Path
```

The variable selects a specific file and lasts for the current terminal session. To reuse the default cache instead, remove the override. The [model registry](../ssc/models.json) supplies the expected filename, download URL and checksum.

## 3. Check readiness

```bash
ssc doctor
```

Read these fields near the end of the report.

| Field | How to interpret it |
| --- | --- |
| `device` | `cpu` is supported. A CUDA device can accelerate inference when available. |
| `checkpoint` | `local` means SSC found a file. `download required` means it still needs the weights. |
| `pinned` | SSC has an expected digest. Check `blockers` as well to detect a mismatch. |
| `blockers` | An empty list means the local checks found no blocking problem. The doctor does not contact the model host or JSOC. |

If the weights are already local, run the environment suite to exercise the loader and a small forward pass.

```bash
ssc self-test --suite environment
```

If the file is missing or a checksum fails, see [model troubleshooting](start/troubleshooting.md#model-and-device). For the normal workflow, continue to [your first HMI observation](guide/index.md#start-with-one-hmi-observation).

## Model provenance and overrides

The [release tag](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/models-2026-12-15) identifies the intake date. Both published assets were checked against the registered digests for dev14. The training dates, precise paper runs, and evaluation splits remain unconfirmed.

`SSC_MODEL_CACHE_DIR` selects a different cache folder. A trusted mirror can be configured with `SSC_UNET_MODEL_URL`. Maintainers can pin a different digest using `SSC_UNET_MODEL_SHA256`. Unset both overrides to restore the registry defaults. Record any changes when reporting results.

## Check for groups outside HARP coverage

The YOLO reference repository uses AGPL-3.0; the model authors have confirmed checkpoint redistribution subject to that licence. Review the [separate terms for YOLO](about/licensing.md#models-and-third-party-code) before redistributing this optional integration or its checkpoint.

After the [HMI walkthrough](guide/index.md#start-with-one-hmi-observation), check that `hmi/` contains one `*.continuum.fits`, one `*.magnetogram.fits` and all corresponding `*.bitmap.fits` files. Keep the original filenames. Save [yolo_model.pt](https://github.com/gyengen/SheffieldSolarCatalog/releases/download/models-2026-12-15/yolo_model.pt) in `ssc-work`. Run this optional CPU diagnostic separately using either the terminal or Python. It recomputes the U-Net prediction and leaves all catalogue products untouched.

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

Here `obs` is an existing `ssc.Observation`. A mismatch saves the JSON report before raising `MissingHarpError`. The command exits with status 2. A successful check returns status 0. Input and alignment failures also require attention. Use a distinct report path per exposure.

1. The detector sees the SSC blended whole-spot mask on the corrected continuum. Pixels outside the mask take the mean intensity of finite non-spot disk pixels. The pinned YOLOv5x diagnostic uses 1024-square input, confidence above 0.25 and suppression at IoU above zero.
2. Each detection box uses top-left image coordinates, with exclusive right and bottom bounds. Convert to the north-up array and check for any overlap with aligned HARP members (bitmap codes 33 and 34 in dev10). Unnumbered HARPs count as coverage even though the catalogue processes only numbered HARPs. A box touching even one member pixel passes. Partial misses can therefore go undetected.
3. For a missing group, use the shortest image-plane distance from the box centre to a numbered HARP member pixel. Lower NOAA numbers break exact ties. Sort boxes left to right, then top to bottom. Restart numbering per neighbour and observation. `NOAA1335_yolo_1` means the first unmatched group nearest NOAA 1335. The number is a proximity label only. With no numbered neighbour use `UNKNOWN_yolo_1`.
4. Review the source observation and bitmap completeness before interpreting an alert. An empty HARP set flags every detection. The check cannot reveal spots already lost by the U-Net mask. It neither revises NOAA assignments nor contributes to any total sunspot number.

The HARP check is experimental. Its PyTorch implementation is specific to the supplied YOLOv5x checkpoint. Independent group annotations and equivalence checks against the providers’ runtime are still needed.
