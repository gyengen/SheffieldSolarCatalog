# 3. Magnetic field modelling

**Exploratory case study — in development.** This demonstration is not a reproduction of a published result or independent scientific verification.

How does the modelled horizontal magnetic field change with height above an active region? Reopen the saved catalogue and run an experimental planar potential-field extrapolation on CPU without rerunning U-Net inference.

Read [2. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md) before interpreting this example. This active-region demonstration is not a validation on a simple, isolated, near-disc-centre spot.

## Compute the model

Run from the workspace containing `july/` and the original `hmi/` FITS directory (created in [4. Online example](../start/online.md)). `extrapolate()` reads the raw magnetogram from `hmi/` on demand.

```python
import ssc

# Compute an experimental planar potential-field height profile for NOAA 13354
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

## Inspect the height profile

![Mean modelled horizontal field by height for NOAA 13354](../assets/profile.svg)

*Modelled mean horizontal field vs. height above NOAA 13354 (1 July 2023). Experimental potential-field output derived from SDO/HMI data courtesy of NASA/SDO and the HMI science team.*

The mean modelled horizontal field magnitude decreases from **131.26 G at 0 Mm** to **75.00 G at 10 Mm** (`_mm` denotes **megametres**). Height `0 Mm` is the remapped lower boundary, where horizontal components are already potential-field model predictions.

Notice that `quality_flags` reports `wide_planar_domain` and `flux_imbalance`: the remapped plane spans more than 300 Mm and carries a net boundary flux imbalance above 0.1. Test domain sensitivity before interpreting the height profile—no independent coronal observations are used.

---

**See also:** [4. Magnetic structure and potential fields](../POTENTIAL.md#data-products-and-model-quality-flags)

[All case studies](index.md) · [← Sunspot group growth](noaa-13354-growth.md) · [Next → Scientific methods](../science/index.md)
