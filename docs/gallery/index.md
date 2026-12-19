# Example gallery

Start with [the real HMI examples](#real-hmi-observation) if you have a catalogue. The first two notebooks use generated data and run offline. The figures and tables below come from executing the notebooks during the documentation build. Use a clean copy in your own Jupyter environment with SSC installed.

## 1. Build a catalogue

[![Continuum view from the generated catalogue](../assets/01_catalogue.png)](01_catalogue.ipynb)

Choose output columns, inspect the continuum and magnetic maps, and reproduce the measurement table from saved results. Finish by planning an HMI request without submitting it.

[Read the walkthrough](01_catalogue.ipynb) · <a href="01_catalogue/01_catalogue.ipynb" download>Download the notebook</a>

## 2. Check a measurement

[![Comparison of the masks used in the verification example](../assets/02_validation.png)](02_validation.ipynb)

Check which umbra belongs to which spot. Change the reference boundary and see how it affects agreement. Compare two estimates of surface area using the same mask.

[Read the walkthrough](02_validation.ipynb) · <a href="02_validation/02_validation.ipynb" download>Download the notebook</a>

## Real HMI observation

[![SSC contours on NOAA 13354](../assets/masks.png)](../guide/index.md#start-with-one-hmi-observation)

[Process one real observation](../guide/index.md#start-with-one-hmi-observation) first. Keep the resulting `july/` directory and the original FITS files. All eight examples share [one reference observation](../science/index.md#reference-observation). They can be run separately. Local IDs such as spot 3 apply only to this catalogue.

<a href="hmi_examples.ipynb" download>Download all eight examples as one notebook</a>

1. [Position and geometry](geometry.md)
2. [Morphology and structure](morphology.md)
3. [Intensity and contrast](intensity.md)
4. [Magnetic properties](magnetism.md)
5. [Active-region properties](regions.md)
6. [Magnetic field modelling](modelling.md)
7. [Quality and reproducibility](quality.md)
8. [Images and segmentation](images.md)
