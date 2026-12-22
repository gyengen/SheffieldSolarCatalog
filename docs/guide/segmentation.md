# 3. Inspect the segmentation

After [Step 2](workflow.md), the catalogue is saved in `research-july/` and the input FITS files are in `hmi/`. Reopen the catalogue in the same workspace. You do not need to download the data or run segmentation again.

## Reopen and check the catalogue

```python
import ssc

catalog = ssc.open_catalog("research-july")
print(catalog.coverage())
print(catalog.failure_table())
print(catalog.verify())

region = catalog.select(noaa=13354)
```

Check that verification reports `'ok': True` and `'gaps': 0` for a complete run. Investigate missing or failed observations before interpreting a sequence; a gap is not a detection of zero sunspots. See [5. Long runs and recovery](../STREAMING.md) if you need to resume the run. Integrity checks do not establish that the segmentation is scientifically correct, so inspect it next.

## Inspect a single observation

Continue in the same Python session (or append the following code to your inspection script).

```python
import numpy as np

# Select the first available observation of NOAA 13354
if len(region) == 0:
    raise ValueError("No observations of NOAA 13354 in this catalogue")
group = region[0]

whole = group.label_mask("whole_spot") > 0
cores = group.label_mask("umbra") > 0
outer = group.label_mask("penumbra_only") > 0
unresolved = whole & ~(cores | outer)

# Confirm cores and penumbra_only are disjoint and stay inside whole_spot
print("Core/penumbra overlap:", bool((cores & outer).any()))
print("Pixels outside whole_spot:", bool(((cores | outer) & ~whole).any()))
print("Cutout shape:", whole.shape)
for label, mask in (
    ("whole_spot", whole),
    ("umbra", cores),
    ("penumbra_only", outer),
    ("unresolved", unresolved),
):
    print(f"{label}: {np.count_nonzero(mask)}")
```

## Inspect the cutout and labels

```python
import matplotlib.pyplot as plt

# Built-in view of the continuum and contours
fig = group.plot()
plt.show()
```

![Whole-spot outlines in cyan and umbral outlines in pink](../assets/masks.png)

*Illustration: NOAA 13354 on 1 July 2023. Your selected frame may differ.*

Check that the contours follow the visible spot boundaries, that umbrae lie inside whole spots, and that unresolved spots are not mistaken for penumbrae. Integer labels identify features; zero denotes background. The pixel counts above are not projection-corrected physical areas.

The label arrays are saved in the catalogue even when FITS products are not exported. For external analysis, if you included `"fits"` in `formats` when processing, you can also read the `WHOLE_SPOT`, `UMBRA`, and `PENUMBRA_ONLY` FITS extensions directly while preserving the FITS World Coordinate System (WCS) and array orientation. PNG exports are for visual inspection only.

---

## Accessing images and masks over time

Each `SunspotGroup` represents one active region at one observation time. For a single frame, use the `group` above. For a sequence, iterate over the selection in time order. SSC loads image data from the original FITS files on demand, so keep the raw archive available. The saved labels can be read independently.

| Accessor | What you get |
| --- | --- |
| `group.time` | Observation time in UTC |
| `group.cutout("continuum")` | SunPy map of limb-darkening-corrected continuum intensity |
| `group.cutout("magnetogram")` | SunPy map of the estimated radial field from the line-of-sight measurement |
| `group.label_mask("whole_spot")` | Integer labels for all detected spots |
| `group.label_mask("umbra")` | Integer labels for individual umbrae |
| `group.label_mask("penumbra_only")` | Spot labels excluding umbrae and unsplit spots |

Continue with the same `region` selection. The example in Step 2 contains three requested hourly observations; only available groups are returned here.

```python
for group in region:
    # Preserve the maps for their world coordinate systems (WCS).
    intensity_map = group.cutout("continuum")
    field_map = group.cutout("magnetogram")

    # These two-dimensional arrays describe the same frame.
    continuum = intensity_map.data
    magnetogram = field_map.data
    spots = group.label_mask("whole_spot")
    umbrae = group.label_mask("umbra")
    penumbrae = group.label_mask("penumbra_only")

    print(group.time, continuum.shape, magnetogram.shape, spots.shape)
```

Each iteration supplies the image arrays and segmentation labels for one frame. Pass them to your preferred plotting or animation tool to create an inspection video. Use consistent intensity and magnetic-field scales and retain the observation timestamps. The cutout size and position can change between observations. For a steady view, use the maps’ WCS to place each frame on a common solar grid. Use nearest-neighbour sampling for integer masks to preserve their labels. Component numbers identify features within a frame and can change between frames.

## Visualising active-region evolution

The movie follows NOAA 13354 from 26 June to 3 July 2023 using 74 observations, a longer sequence than the short workflow above. Switch views without losing the observation time, or pause and step through the sequence.

<iframe src="../assets/noaa-13354-player.html" title="NOAA 13354 continuum, radial magnetic field and SSC segmentation" loading="lazy" style="border:0;width:100%;height:clamp(490px,78vh,810px);display:block"></iframe>

[Open the player](../assets/noaa-13354-player.html) · [Download the MP4](../assets/noaa-13354.mp4) · [Observation times (CSV)](../assets/noaa-13354-times.csv)

The panels share a 250 × 110 Mm field centred at Carrington longitude 166° and latitude 15° N. North is up and west is right.

- **Continuum** shows corrected intensity from SDO/HMI.
- **Magnetogram** uses the separately downloaded SHARP vector radial field, `Br`. The SSC cutout in the code above instead estimates the radial field from the line-of-sight measurement.
- **Segmentation** shows umbrae in yellow, penumbrae in turquoise and unsplit spots in purple. A dark gap appears inside the largest umbra on 1 July around 17:00 UTC in this pre-`dev28` movie; the continuum remains dark there. See [1. Dark-umbra U-Net dropout](../issues/dark-umbra-dropout.md) for the root cause and the `soft_25_35` mitigation introduced in `0.2.0.dev28`.

Each observation lasts one sixth of a second. The sampling interval changes from six hours to one hour on 1 July at 00:00 TAI. The movie therefore covers less solar time per second after that point. Timestamps show nominal record times converted to UTC.

*Observations courtesy of NASA/SDO and the HMI science team.*

**See also:** [FITS labels and coordinate grids](../DATA_DICTIONARY.md#images-and-provenance)

Once you have checked the available frames and noted any segmentation or coverage problems, continue with the same catalogue in Step 4. Visual inspection is a quality-control step, not a guarantee of measurement accuracy.

[Next: 4. Analyse and export →](analyse.md)
