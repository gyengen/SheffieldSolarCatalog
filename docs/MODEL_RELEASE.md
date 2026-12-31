# 5. Model provenance and checks

This page documents the provenance of the published U-Net weights and environment overrides for offline caches, mirrors, or custom checkpoints. For installing PyTorch, downloading `unet_model.pth`, and running `ssc doctor`, see [1. Install SSC and model](start/install.md) and [2. Verify installation](start/verify.md).

## Model provenance

The [models-2026-12-15 release](https://github.com/gyengen/SheffieldSolarCatalog/releases/tag/models-2026-12-15) hosts the default U-Net whole-spot segmentation weights ([unet_model.pth](https://github.com/gyengen/SheffieldSolarCatalog/releases/download/models-2026-12-15/unet_model.pth), ~128 MB, BSD-2-Clause), corresponding to the authors' Chen et al. (2025) model. The release tag marks the intake date, and the checkpoint matches its SHA-256 digest pinned in [ssc/models.json](../ssc/models.json) (optional archival fields such as `epoch` are not yet populated in the registry).

Review [Licensing and reuse](about/licensing.md#models-and-third-party-code) before redistributing model weights.

## Cache, mirror, and checkpoint overrides

You can override the default U-Net cache, download URL, or checkpoint via environment variables:

| Variable | Effect |
| --- | --- |
| `SSC_UNET_CHECKPOINT` | Point directly to a local `.pth` file (for offline or air-gapped machines). SSC **always** verifies its SHA-256 digest against `ssc/models.json`, so custom or retrained weights also require setting `SSC_UNET_MODEL_SHA256`. |
| `SSC_MODEL_CACHE_DIR` | Change the local model cache directory (default `~/.cache/sheffield-solar-catalog`). |
| `SSC_UNET_MODEL_URL` | Download `unet_model.pth` from a trusted HTTPS mirror. |
| `SSC_UNET_MODEL_SHA256` | Override the expected SHA-256 digest for a custom or mirrored U-Net checkpoint. |

Unset `SSC_UNET_CHECKPOINT`, `SSC_MODEL_CACHE_DIR`, `SSC_UNET_MODEL_URL`, and `SSC_UNET_MODEL_SHA256` to restore the registry defaults, and record any overrides when publishing results.

---

[Methods overview](science/index.md) · [← 4. Magnetic structure and potential fields](POTENTIAL.md) · [Explore the Python API →](api/index.md)
