# Model integration status and known limitations

## Checkpoint

The [checkpoint registry](../ssc/models.json) records the supplied weights. Follow the [local setup](MODEL_RELEASE.md) for the published release assets. The optional YOLO check can report missing groups independently.

## Scientific validation

The network returns one whole-sunspot mask. SSC then uses a fixed foreground K-means procedure whose independent validation is pending. The published count comparison addresses a different endpoint. See the [model card](MODEL_CARD.md) for the differences and the [verification report](../VERIFICATION.md#interpretation) for the scope of the checks. Magnetic quantities and the optional potential-field analysis remain experimental.

The model was developed for single-channel 4096 × 4096 continuum images. SSC
rejects other dimensions rather than resizing and changing the pixel scale.
Other resolutions need a separately validated model procedure.

The network mask is intersected with numbered HARP regions to associate spots
with NOAA numbers. Unnumbered HARPs are ignored. Connected network regions may
merge nearby spots; disconnected small network detections are retained when
they exceed the current contour-area floor. SSC does not include an instance
separation network or a scientifically validated minimum spot-size cutoff.

## Implementation review

See [verification results](../VERIFICATION.md) and the [model card](MODEL_CARD.md) for current limitations.

## Remaining preprocessing sensitivity

The reference U-Net uses min/max scaling. The separate peak screen uses a common zero-to-maximum intensity scale across each observation. Extreme pixels can change both steps. Fixed peak-height and separation thresholds may exclude small or low-contrast structures. Report the unsplit fraction by size and disk position.

## Current test coverage

See [alignment and tests](ALIGNMENT.md). Real checkpoint verification covers one HMI record. The earlier [dev8 geometry study](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/docs/VALIDATION.md) identified a Carrington longitude offset of about 0.0134 degrees at the tested centroids and a parallel-ray field approximation. These conventions remain unchanged in dev9. Magnetic products are experimental.
