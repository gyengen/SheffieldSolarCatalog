# Licensing and reuse

## SSC core

Copyright © 2026 Norbert G. Gyenge. The [BSD-2-Clause licence](../../LICENSE) permits use, modification, and redistribution of the SSC core for research, teaching, and commercial purposes.

- **Source distributions** must retain the copyright notice, both conditions, and the disclaimer.
- **Binary distributions** must reproduce those same items in the documentation or other materials supplied with the distribution.

Keep the [third-party notices](../../THIRD_PARTY_NOTICES.md) with the software. The wheel includes both files in its `.dist-info/licenses/` directory. These obligations apply independently of the [request to cite SSC](index.md#cite-your-analysis) in research publications.

## Models and third-party code

The trained U-Net checkpoint (`unet_model.pth`) is downloaded separately and is not bundled inside the Python package.

| Component | Rights and reuse |
| --- | --- |
| [U-Net](https://github.com/cjing00923/Automated-Sunspot-Segmentation) and `unet_model.pth` | J. Chen and Y. Wang. BSD-2-Clause confirmed for both implementation and weights. |
| MorphSnakes comparison (`ssc/_morphsnakes.py`) | P. M. Neila, BSD-3-Clause. Retain the notice and observe the non-endorsement condition. |

When redistributing model files, comply with their respective licence terms. A public download and a matching SHA-256 digest establish availability and file identity only. See the [model registry](../../ssc/models.json) and [5. Model provenance and checks](../MODEL_RELEASE.md).

## Observations and figures

Credit NASA/SDO and the HMI science team for SDO/HMI observations. Follow the source provider's terms for data, images, and derived material. The core software licence grants no additional rights to third-party material.
