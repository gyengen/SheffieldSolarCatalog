# Licensing and reuse

## SSC core

Copyright © 2026 Norbert G. Gyenge. The [BSD-2-Clause licence](../../LICENSE) permits use, modification and redistribution of the SSC core for research, teaching and commercial purposes.

- **Source distributions** must retain the copyright notice, both conditions and the disclaimer.
- **Binary distributions** must reproduce those same items in the documentation or other materials supplied with the distribution.

Keep the [third-party notices](../../THIRD_PARTY_NOTICES.md) with the software. The wheel includes both files in its `.dist-info/licenses/` directory. These obligations apply independently of the [request to cite SSC](index.md#cite-your-analysis) in research publications.

## Models and third-party code

The core licence does not cover every file used by an SSC workflow. Neither trained checkpoint is included in the Python package.

| Component | Rights and reuse |
| --- | --- |
| [U-Net](https://github.com/cjing00923/Automated-Sunspot-Segmentation) and `unet_model.pth` | Jing Chen and Yimin Wang. BSD-2-Clause has been proposed for the implementation and weights. Permission remains unconfirmed for both. |
| Optional YOLOv5x check and `yolo_model.pt` | The [reference repository](https://github.com/cjing00923/cjing00923-sunspot_group_detection_yolov5/blob/d36c3d124bfee99c94b7a462aa4a6c357d419f6f/LICENSE) uses AGPL-3.0. Terms for the SSC integration and checkpoint remain under review. See [Ultralytics licensing](https://www.ultralytics.com/license). |
| MorphSnakes comparison | P. M. Neila, BSD-3-Clause. Retain the notice and observe the non-endorsement condition. |
| Limb-darkening reference | Angel Daniel Martínez Cifuentes, MIT. Retain the copyright and permission notice. |

Before redistributing model files, confirm the applicable permissions with their rights holders. A public download and a matching SHA-256 digest establish availability and file identity only. See the [model registry](../../ssc/models.json) and [model preparation guide](../MODEL_RELEASE.md).

## Observations and figures

Credit NASA/SDO and the HMI science team for SDO/HMI observations. Follow the source provider’s terms for data, images and derived material. The core software licence grants no additional rights to third-party material.
