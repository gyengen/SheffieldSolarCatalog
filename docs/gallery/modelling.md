# Magnetic field modelling

How does the modelled horizontal field change with height? Reopen the catalogue with the original FITS files accessible. This recomputes an experimental potential field on CPU for the rectangular region. It does not rerun U-Net.

## Run the example

Use the single observation from [your first HMI run](../guide/index.md#start-with-one-hmi-observation). Run this code from the directory containing `july/`. The reference results use SSC 0.2.0.dev18 on CPU, NOAA 13354, HARP 9729, on 1 July 2023 at 11:59:08.900 UTC.

```python
import ssc

region = ssc.open_catalog("july").select(noaa=13354)
model = region.extrapolate(
    heights_mm=[0, 1, 2, 5, 10],
    targets=("region",),
    device="cpu",
)
profile = model.measure()
print(profile[[
    "height_mm", "mean_bh", "quality_flags",
]].to_string(index=False))
```

## Read the result

![Mean modelled horizontal field by height for the reference region](../assets/profile.svg)

The mean horizontal magnitude falls from **131.26 G at 0 Mm** to **75.00 G at 10 Mm**. Here `_mm` denotes megametres. Height zero is the remapped model boundary. The horizontal field there is already a model output.

The run reports `wide_planar_domain` and `flux_imbalance`. The plane spans more than 300 Mm and the boundary has a substantial net flux. Test domain sensitivity before interpreting the decrease. No independent coronal measurements were used.

[Boundary conditions, Fourier solver and quality flags](../POTENTIAL.md#numerical-conventions-and-limitations)

[All HMI examples](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight examples</a>
