# Methods draft for the recorded run

We used Sheffield Solar Catalog 0.2.0.dev8 to process generated synthetic FITS inputs from 2023-07-01T12:00:00 UTC up to but excluding 2023-07-01T13:00:00 UTC at intervals of 60 min. The run covered 1 requested sampling slot and recorded 0 incomplete slots. Numbered active regions were processed at 1 of the requested times. The execution status was finished.

This synthetic demonstration used a deterministic intensity threshold for the whole-spot mask. It provides no evidence of trained segmentation accuracy.

Within each numbered HARP, we retained whole-spot pixels with bitmap values greater than one. We adapted the two-peak screen and K-means method of Wang et al. (2026, doi:10.3847/1538-4357/ae22d6). Corrected intensities were rounded to 256 levels between zero and the finite positive disk maximum. Each eight-connected spot required at least two peaks in its zero-padded histogram (minimum height 10, prominence 2, separation 90 bins). We minimised the two-cluster squared error on foreground pixels separately for each eligible spot, assigning the darker cluster to the umbra. We required at least two pixels per component and a contour area greater than 1 square pixel. We retained only whole-spot measurements when the screen failed or no core survived filtering. Independent boundary validation is pending.

Surface areas were calculated from the spherical Jacobian of the heliographic coordinates using a solar radius of 695700 km. Line-of-sight fields were converted under a radial-field approximation. Magnetic measurements and other derived diagnostics are experimental. Flux estimates integrated the radial field over the pixel surface areas. HARP totals were kept separate because footprints can overlap.

Across HARP observations, the catalogue contains 1 whole-spot detections, of which 0 were unsplit. The number of retained umbral components is 1. Each HARP and exposure contributes separately, including any overlapping detections.

The experimental potential-field model used a zero-padded local Cartesian Fourier solution with 0.5 Mm spacing and retained the uniform vertical mode. Requested heights were 0.0, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0, 50.0, 75.0, 100.0 Mm. Profiles were sampled over fixed footprints. Elevated fields are model estimates. The decay index used the logarithmic slope of the mean horizontal field above the photospheric polarity inversion line with reversed sign. Inspect coverage and domain flags before interpreting individual profiles.

Run ID b15f656fad434ce4b66add144c427025. Source SHA-256 b673703482f54f2778555d5d136290831960c7265d248765f68ad49ce378ed7f. The accompanying catalogue manifest records the input inventory, coverage and execution environments.
