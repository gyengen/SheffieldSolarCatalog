# SSC licensing and third-party notices

The [BSD-2-Clause licence](LICENSE) covers the SSC core © 2026 Norbert G. Gyenge. It does not relicense upstream code, model weights, observations or dependencies. The following notices apply alongside the core licence. Keep them with redistributed copies.

## Model code and weights

- **U-Net**. Jing Chen and Yimin Wang hold the rights to the U-Net implementation and weights identified by SSC. The network in `ssc/neural.py` follows [Automated Sunspot Segmentation](https://github.com/cjing00923/Automated-Sunspot-Segmentation). Permission to distribute the implementation and `unet_model.pth` under BSD-2-Clause remains unconfirmed. No such grant is made here.
- **YOLOv5x**. The optional group check in `ssc/_yolo.py` and `ssc/_yolo_weights.py` references the [detector at the pinned revision](https://github.com/cjing00923/cjing00923-sunspot_group_detection_yolov5/blob/d36c3d124bfee99c94b7a462aa4a6c357d419f6f/LICENSE). That repository uses AGPL-3.0. The applicability to the SSC integration and redistribution of `yolo_model.pt` remains under review. See [Ultralytics licensing](https://www.ultralytics.com/license).
- Neither checkpoint is bundled in the wheel or source distribution. The [registry](ssc/models.json) identifies the files by SHA-256. A download link or verified digest confers no additional rights.

## Scientific references and data

- [Wang et al. (2026)](https://doi.org/10.3847/1538-4357/ae22d6) informed SSC’s foreground K-means procedure. The relative contrast criterion is specific to SSC.
- The offline example uses generated images. The [HMI tests](TESTING.md) include numerical WCS metadata and binary masks derived from the 1 July 2023 SDO/HMI observation supplied by the U-Net reference project. The original HMI FITS files and labelled sunspot images are excluded. Follow SDO/HMI and JSOC acknowledgement and data-use requirements for actual exports.
- Python dependencies retain their respective licences.
- `ssc/_morphsnakes.py` is a reduced adaptation of [MorphSnakes](https://github.com/pmneila/morphsnakes) by P. Márquez Neila, used for the explicit legacy comparison. Its BSD-3-Clause notice follows.

## MorphSnakes upstream notice

Copyright (c) 2013-2015, P. M. Neila

All rights reserved.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

* Redistributions of source code must retain the above copyright notice, this
  list of conditions and the following disclaimer.
* Redistributions in binary form must reproduce the above copyright notice, this
  list of conditions and the following disclaimer in the documentation and/or
  other materials provided with the distribution.
* Neither the name of morphsnakes nor the names of its contributors may be
  used to endorse or promote products derived from this software without
  specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON
ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

## Limb-darkening reference

The reference for `ssc/preprocess.py` is [Limb_darkening](https://github.com/AngelDMartinezC/Limb_darkening/blob/7af4700a8382f109c841e768045593e83e83b25a/LICENSE). Its notice follows.

MIT License

Copyright (c) 2025 Angel Daniel Martínez Cifuentes

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
