# Quality and reproducibility

Why do some whole spots have no measured umbra? Inspect the status and the number of usable continuum pixels. Keep the original inputs available for verification.

## Run the example

Use the single observation from [your first HMI run](../guide/index.md#start-with-one-hmi-observation). Run this code from the directory containing `july/`. The reference results use SSC 0.2.0.dev18 on CPU, NOAA 13354, HARP 9729, on 1 July 2023 at 11:59:08.900 UTC.

```python
import ssc

catalog = ssc.open_catalog("july")
print(catalog.parameters()["version"])
print(catalog.verify())
region = catalog.select(noaa=13354)
spots = region.spots(columns="all")
unsplit = spots.quality_flags.str.split("|", regex=False).apply(
    lambda flags: "unsplit" in flags
)
small = spots.n_valid < 20
print("Unsplit:", unsplit.sum())
print("Below 20 pixels:", (small & unsplit).sum())
print("Other unsplit:", (~small & unsplit).sum())
```

## Read the result

The original run verified 67 files with zero gaps. The number of files depends on the selected formats. A successful integrity check establishes that the saved files match their recorded digests.

| Whole-spot status | Count |
| --- | ---: |
| Fewer than 20 valid pixels, unsplit | 15 |
| At least 20 valid pixels, unsplit | 1 |
| Resolved | 12 |

The 20-pixel boundary here is a reporting choice. Earlier SSC versions needed at least 20 samples to populate two histogram peaks. Dev18 instead checks whether the darker cluster averages at least 15% below the brighter cluster. All 15 small spots in this patch remain unresolved. The flag alone cannot distinguish insufficient contrast from a failed fit or the removal of isolated pixels.

These counts describe detection behaviour. They cannot establish how many real umbrae were missed. Retain the manifest, original files, weights and run configuration to investigate further.

[Relative contrast](../MODEL_CARD.md#umbra-separation) · [Reproduce a run](../REPRODUCIBILITY.md)

[All HMI examples](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight examples</a>
