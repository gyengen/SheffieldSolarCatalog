# 7. Quality and reproducibility

Why do some whole spots have no measured umbra, and how do you audit a saved catalogue before citing it? Verify SHA-256 checksums across all outputs and raw inputs, then inspect the `unsplit` whole spots in NOAA 13354 by pixel count.

## Run the example

Run from the workspace containing `july/` and the original `hmi/` FITS directory (created in [4. Online example](../start/online.md)). `catalog.verify()` hashes both saved outputs and the raw FITS files in `hmi/`.

```python
import ssc

# Verify saved outputs and raw FITS checksums, then inspect unsplit spots
catalog = ssc.open_catalog("july")
print("SSC version:", catalog.parameters()["version"])
print("Verify:", catalog.verify())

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

The reference run verified **67 files with zero gaps** (exact file count depends on your selected `formats`). A passing integrity check confirms that every output and raw FITS file matches its recorded SHA-256 digest.

| Whole-spot status | Count |
| --- | ---: |
| Fewer than 20 valid pixels, `unsplit` | 15 |
| At least 20 valid pixels, `unsplit` | 1 |
| Resolved into umbra and penumbra | 12 |

The 20-pixel threshold above is a reporting cut for inspection: SSC's umbral separator checks whether the darker K-means cluster averages at least 15% below the brighter cluster (replacing an older 20-sample histogram-peak rule). In this region, all 15 spots below 20 pixels remain `unsplit`. The flag alone cannot distinguish insufficient physical contrast from spatial-averaging dilution or isolated-pixel filtering, nor can it count missed physical umbrae without independent annotations.

---

**See also:** [Umbra separation](../MODEL_CARD.md#umbra-separation) · [5. Reproduce and share](../REPRODUCIBILITY.md)

[All case studies](index.md#real-hmi-observation) · <a href="hmi_examples.ipynb" download>Download all eight case studies</a> · [Next: 8. Images and segmentation →](images.md)
