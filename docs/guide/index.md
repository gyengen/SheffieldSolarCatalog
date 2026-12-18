# Work with a catalogue

A streamed run records three levels of information. **Coverage** describes each requested exposure. **Regions** group measurements by HARP and NOAA number. **Features** describe whole spots, umbrae and penumbra-only masks.

## Count once per feature

Open the output from [your first example](../start/index.md). A single mask can produce both continuum and magnetic measurement rows. Use the feature views to count each spot once.

```python
import ssc

catalog = ssc.open_catalog("first-example")
print(catalog.coverage())
print(catalog.regions())
print(catalog.spots(columns=["area_msh", "lat_deg", "lon_deg", "quality_flags"]))
print(catalog.umbrae())
```

Individual IDs belong to one exposure. A time series of detections does not track physical spots across frames.

## Decide what to keep

| Research task | Where to start |
| --- | --- |
| Select measurement columns or export another format | [Choosing results](../OUTPUTS.md) |
| Check a field's units or missing values | [Data dictionary](../DATA_DICTIONARY.md) |
| Understand which settings can change | [Parameters](../PARAMETERS.md) |
| Process a month or resume a stopped run | [Streaming](../STREAMING.md) |
| Archive a result for a paper | [Reproducibility](../REPRODUCIBILITY.md) |
| Explore experimental field estimates | [Magnetic modelling](../POTENTIAL.md) |

Keep the full run directory if you intend to reopen the catalogue. Keep original FITS files to regenerate images. Share the manifest with exported tables so field definitions and scientific qualifications travel with them.
