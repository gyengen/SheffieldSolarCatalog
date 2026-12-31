# 3. Inspect the segmentation

After [Step 2](workflow.md), the catalogue is saved in `research-july/` and the input FITS files are in `hmi/`. Reopen the catalogue from the same workspace to inspect the segmentation and its measurements. No new download or inference is needed.

## Inspect the cutout and measurements

Select NOAA 13354 at a specific observation time, display its segmentation, and print the corresponding catalogue of whole-spot measurements.

```python
import ssc
import matplotlib.pyplot as plt

catalog = ssc.open_catalog("research-july")

# Select an active region at a specific observation time (UTC)
observation = catalog.select(
    noaa=13354,
    time="2023-07-01 11:59:08.900"
)

# Retrieve the active-region object
group = observation[0]

# Visualise the segmentation
group.plot()
plt.show()

# Display the corresponding scientific measurements
print(observation.spots())
```

The following is an excerpt of the measured reference catalogue for this observation (first three of 28 whole spots, selected columns and rounded values):

| `spot_id` | `lat_deg` | `lon_deg` | `area_msh` | `unsigned_flux_mx` | `quality_flags` |
| ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 12.80 | 159.97 | 0.11 | 2.770e18 | unsplit |
| 2 | 13.35 | 158.38 | 45.95 | 1.148e21 | ok |
| 3 | 15.03 | 160.55 | 388.40 | 8.504e21 | ok |

Positions are Stonyhurst latitude and Carrington longitude in degrees. Area is measured in millionths of a solar hemisphere (MSH); unsigned magnetic flux is in maxwells (Mx), derived from line-of-sight magnetograms under the radial-field approximation. This excerpt is from the reference run, not a fixed expected output: results can vary with the SSC version and model settings.

The timestamp is the actual HMI continuum exposure start (`DATE-OBS`), not the nominal UTC request time of `11:59:23`. If this observation is unavailable in your run, inspect `catalog.select(noaa=13354).times` and select an available exposure.

`select()` returns a filtered catalogue (`CatalogIndex`), even when selecting a single observation. Indexing it with `[0]` retrieves the first `SunspotGroup` object, which contains the region's images and segmentation. For this reference observation, NOAA 13354 corresponds to HARP 9729.

The plot shows the continuum cutout, whole-spot outlines in blue and umbral outlines in white, with solar coordinates.

![Stylised reference overlay of whole-spot outlines in cyan and umbral outlines in pink](../assets/masks.png)

*Reference illustration of NOAA 13354 on 1 July 2023; its colours differ from the built-in plot.*

Check whether the detected boundaries follow the visible sunspots and whether the detected umbral cores are plausible. The table returned by `observation.spots()` is a pandas DataFrame with one row per detected whole spot in the selected observation. It includes the spot identifier, position, projection-corrected area, unsigned magnetic flux and quality flags. Whole-spot area includes the umbra. In a Jupyter notebook, use `observation.spots()` directly to display the formatted table. See [Data dictionary](../DATA_DICTIONARY.md) for definitions and units.

## Access images and segmentation masks

The same `SunspotGroup` object provides access to the underlying data used for the visualisation.

```python
# Retrieve the image cutouts
continuum = group.cutout("continuum")
magnetogram = group.cutout("magnetogram")

# Retrieve the segmentation label arrays
spots = group.label_mask("whole_spot")
umbrae = group.label_mask("umbra")
penumbrae = group.label_mask("penumbra_only")
```

| Object | What it contains |
| --- | --- |
| `continuum` | SunPy map of limb-darkening-corrected continuum intensity. |
| `magnetogram` | SunPy map of the estimated radial field from the line-of-sight measurement. |
| `spots` | Two-dimensional NumPy integer array identifying whole spots, including umbrae. |
| `umbrae` | Two-dimensional NumPy integer array identifying individual umbral cores. |
| `penumbrae` | Two-dimensional NumPy integer array identifying resolved penumbrae, excluding umbrae and unsplit spots. |

The image maps contain two-dimensional pixel arrays (available as `continuum.data` and `magnetogram.data`) and their World Coordinate Systems (WCS). The label arrays use the corresponding cutout pixel grid, with zero denoting background and positive integers identifying detected features. Spot identifiers are local to the observation; they do not track features over time.

SSC loads the image data from the original FITS archive on demand. The label arrays are saved in the catalogue independently of FITS exports. If you included `"fits"` in `formats` when processing, you can also read the `WHOLE_SPOT`, `UMBRA` and `PENUMBRA_ONLY` FITS extensions directly in other tools.

## Accessing images and masks over time

To inspect the evolution of the active region, select it without specifying a time. This returns all available observations of NOAA 13354 in the saved catalogue.

```python
region = catalog.select(noaa=13354)

for group in region:
    # Each iteration represents one active-region observation
    continuum = group.cutout("continuum")
    magnetogram = group.cutout("magnetogram")
    spots = group.label_mask("whole_spot")
    umbrae = group.label_mask("umbra")
    penumbrae = group.label_mask("penumbra_only")

    print(group.time)
```

The loop supplies each observation in chronological order, with its UTC timestamp, image maps and segmentation labels. The example in Step 2 requests three hourly observations; only available groups are returned. Pass the maps and label arrays to your preferred plotting or animation tool to create an inspection video.

Use consistent intensity and magnetic-field scales and retain the observation timestamps. Cutout size and position can change between observations. For a steady view, use the maps' WCS to place each frame on a common solar grid, using nearest-neighbour sampling for integer labels.

## Visualising active-region evolution

### Save one figure per observation

You can create your own inspection video by saving the built-in SSC plot for each observation of an active region. Run the following example from the workspace containing `research-july/`.

```python
from pathlib import Path
import matplotlib.pyplot as plt
import ssc

catalog = ssc.open_catalog("research-july")
region = catalog.select(noaa=13354)

# Create a new folder for the video frames
folder = Path("frames-noaa13354")
folder.mkdir()

# Save each observation as a numbered PNG image
for i, group in enumerate(region):
    fig = group.plot()
    fig.savefig(folder / f"frame-{i:04d}.png", dpi=120)
    plt.close(fig)
```

The loop saves one figure per available observation in chronological order: `frame-0000.png`, `frame-0001.png`, and so on. Each figure includes the continuum cutout, segmentation contours and observation time. Use a new folder for each sequence to avoid mixing old and new frames. Keep the same figure size and resolution throughout the sequence (use the default SSC plot size, and do not crop individual frames with `bbox_inches="tight"`).

### Convert the frames to a video

Use your preferred video-making software to combine the PNG files. For example, [FFmpeg](https://ffmpeg.org/) is a free command-line tool that can combine the numbered frames into an MP4 video. **FFmpeg is not part of SSC**; you must [install it separately](https://ffmpeg.org/download.html) before running this command in your terminal:

```bash
ffmpeg -framerate 2 -i frames-noaa13354/frame-%04d.png -c:v libx264 -pix_fmt yuv420p -movflags +faststart noaa13354.mp4
```

This creates `noaa13354.mp4` at two frames per second using H.264 video, suitable for viewing in a web browser. Increase the frame rate for a longer sequence if desired. Each observation receives the same playback duration; missing or unevenly spaced observations are not interpolated.

This is a simple inspection movie. SSC plots individual cutouts, so the region can shift or change scale between frames. For a scientific comparison on a common solar grid, use the image maps and label arrays described above.

### Example: extended observation sequence

The following separately prepared movie follows NOAA 13354 from 26 June to 3 July 2023 using 74 observations, a longer sequence than the short workflow above. The continuum, magnetogram and segmentation are displayed together and synchronised in time. Play, pause or step through the sequence.

<iframe src="../assets/noaa-13354-player.html" title="NOAA 13354 continuum, radial magnetic field and SSC segmentation" loading="lazy" style="border:0;width:100%;height:clamp(490px,78vh,810px);display:block"></iframe>

[Open the player](../assets/noaa-13354-player.html) · [Download the MP4](../assets/noaa-13354.mp4) · [Observation times (CSV)](../assets/noaa-13354-times.csv)

The panels share a 250 × 110 Mm field centred at Carrington longitude 166° and latitude 15° N. North is up and west is right.

- **Continuum** shows corrected intensity from SDO/HMI.
- **Magnetogram** uses the separately downloaded SHARP vector radial field, `Br`. The SSC cutout in the code above instead estimates the radial field from the line-of-sight measurement.
- **Segmentation** shows umbrae in yellow, penumbrae in turquoise and unsplit spots in purple. A dark gap appears inside the largest umbra on 1 July around 17:00 UTC in this pre-`dev28` movie; the continuum remains dark there. See [2. Dark-umbra U-Net dropout](../issues/dark-umbra-dropout.md) for the root cause and the `soft_25_35` mitigation introduced in `0.2.0.dev28`.

Each observation lasts one sixth of a second. The sampling interval changes from six hours to one hour on 1 July at 00:00 TAI. The movie therefore covers less solar time per second after that point. Timestamps show nominal record times converted to UTC.

*Observations courtesy of NASA/SDO and the HMI science team.*

**See also:** [FITS labels and coordinate grids](../DATA_DICTIONARY.md#images-and-provenance)

Once you have checked the available frames and noted any segmentation or coverage problems, continue with the same catalogue in Step 4. Visual inspection is a quality-control step, not a guarantee of measurement accuracy.

---

[Next: 4. Analyse and export →](analyse.md)
