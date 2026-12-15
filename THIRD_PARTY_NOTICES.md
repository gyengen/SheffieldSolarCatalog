# Attribution and rights review

- The Sheffield Solar Catalog is derived from the [SSC project](https://github.com/gyengen/SheffieldSolarCatalog). The link identifies the legacy project. Confirm the grant applicable to this revision before redistribution.
- The [Wang et al. method](https://doi.org/10.3847/1538-4357/ae22d6) informs SSC’s independently implemented foreground K-means procedure. See [model card](docs/MODEL_CARD.md).
- Used only by the explicit validation comparator, `ssc/_morphsnakes.py` is a reduced adaptation of [MorphSnakes](https://github.com/pmneila/morphsnakes) by P. Márquez Neila. See Márquez-Neila, Baumela and Álvarez, *A morphological approach to curvature-based evolution of curves and surfaces*, IEEE TPAMI. The upstream [BSD-3-Clause notice](https://github.com/pmneila/morphsnakes/blob/master/LICENSE) appears below. Confirm the revision of the historical SSC adaptation before release.
- `ssc/neural.py` follows the U-Net in [Automated Sunspot Segmentation](https://github.com/cjing00923/Automated-Sunspot-Segmentation). Confirm the terms for the code and weights separately. No trained weights are bundled.
- The offline example uses generated images. The [HMI tests](TESTING.md) include numerical WCS metadata and binary masks derived from the 1 July 2023 SDO/HMI observation supplied by the U-Net reference project. The original HMI FITS files and labelled sunspot images are excluded. Follow SDO/HMI and JSOC acknowledgement and data-use requirements for actual exports.
- The optional group check implements YOLOv5x operations for the supplied checkpoint. The [reference detector](https://github.com/cjing00923/cjing00923-sunspot_group_detection_yolov5) and pinned reference files are documented in ssc/models.json. Confirm applicable terms before releasing code or weights.
- Python dependencies retain their own terms. Consult the pinned distributions for their licence files.

This file records attribution and open questions. It does not establish permission to publish third-party code or weights.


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
