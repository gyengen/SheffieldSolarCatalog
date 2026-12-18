# Model installation and optional HARP check

SSC uses [models.json](../ssc/models.json) for the default filename, SHA-256 and release address. The supplied checkpoints were identified on 15 December 2026. Their training dates, precise paper runs, evaluation splits and redistribution rights are unconfirmed. The release tag denotes the intake date.

## Use a private copy now

```bash
python -m pip install ".[nn]"
export SSC_UNET_CHECKPOINT="/path/to/unet_model.pth"
ssc doctor --device cpu
```

Use `ssc.run` as usual. Only U-Net is needed for standard inference. With no local path SSC looks for `unet_model.pth` under `~/.cache/sheffield-solar-catalog` or `SSC_MODEL_CACHE_DIR`. Missing weights trigger an HTTPS download to a temporary file. The file must pass the SHA-256 check before it enters the cache. The [published assets](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/models-2026-12-15) were checked against both registered digests for dev14. Run `ssc self-test --suite environment` with a local checkpoint to exercise the loader and a small forward pass. The doctor command checks configuration locally and cannot verify that a remote asset is live. A trusted mirror can be set with `SSC_UNET_MODEL_URL`. A maintainer can deliberately pin a different digest using `SSC_UNET_MODEL_SHA256`. Unset both variables to restore the defaults.

## Check for groups outside HARP coverage

Use one matched observation in a folder with one *.continuum.fits, one *.magnetogram.fits and all corresponding *.bitmap.fits files. Use the original filenames. Run this optional CPU diagnostic separately. It recomputes the U-Net prediction and leaves all catalogue products untouched.

```bash
python -m ssc.yolo_check ./one-observation --yolo /path/to/yolo_model.pt --report check.json
```

```python
from ssc.yolo_check import check_observation, MissingHarpError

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

## Publish the model files separately

1. Confirm rights, attribution and paper checkpoint identities. Keep the weights private until cleared. The source tree ignores *.pt and *.pth files.
2. Use the repository `gyengen/SheffieldSolarCatalog`, or edit the two download addresses before tagging if the target changes. Create a separate GitHub Release with the exact tag `models-2026-12-15`. Attach the original files individually as `unet_model.pth` and `yolo_model.pt` with the registry and checksums. A ZIP cannot substitute for the raw U-Net asset.
3. Check the public download in a disposable empty cache. Compare both SHA-256 values with the Git-tracked registry. Mark hosting as published in the metadata only after verification. Archive the authorised models with a version-specific DOI and keep previous releases accessible. For new bytes assign a new tag, digest and artifact ID.
4. Tag the code independently as `v0.2.0.dev9`. The supplied wheel has been built with the proposed URL. Rebuild if any source or registry field changes. The GitHub URL is an address reservation in the code only. No external record has been created.

```bash
unset SSC_UNET_MODEL_URL SSC_UNET_CHECKPOINT SSC_UNET_MODEL_SHA256
export SSC_MODEL_CACHE_DIR="$(mktemp -d)"
python -c 'from ssc.neural import ensure_checkpoint; print(ensure_checkpoint())'
```

The HARP check is experimental. Its PyTorch implementation is specific to the supplied YOLOv5x checkpoint. Independent group annotations and equivalence checks against the providers’ runtime are still needed.
