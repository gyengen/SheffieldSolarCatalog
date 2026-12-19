# Cookbook

Start with [the real HMI examples](#real-hmi-observation) if you already have a catalogue from Getting started. The validation notebook below uses generated data and runs offline. The figures and tables come from executing the notebook during the documentation build. Use a clean copy in your own Jupyter environment with SSC installed.

## Check a measurement

[![Comparison of the masks used in the verification example](../assets/02_validation.png)](02_validation.ipynb)

Check which umbra belongs to which spot. Change the reference boundary and see how it affects agreement. Compare two estimates of surface area using the same mask.

[Read the walkthrough](02_validation.ipynb) · <a href="02_validation/02_validation.ipynb" download>Download the notebook</a>

## Real HMI observation

[![SSC contours on NOAA 13354](../assets/masks.png)](../start/online.md)

[Process one real observation](../start/online.md) first. Keep the resulting `july/` directory and the original FITS files. All eight examples share [one reference observation](../science/index.md#reference-observation). They can be run separately. Local IDs such as spot 3 apply only to this catalogue.

<a href="hmi_examples.ipynb" download>Download all eight examples as one notebook</a>

1. [Position and geometry](geometry.md)
2. [Morphology and structure](morphology.md)
3. [Intensity and contrast](intensity.md)
4. [Magnetic properties](magnetism.md)
5. [Active-region properties](regions.md)
6. [Magnetic field modelling](modelling.md)
7. [Quality and reproducibility](quality.md)
8. [Images and segmentation](images.md)
