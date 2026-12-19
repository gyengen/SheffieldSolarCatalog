# Known limitations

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

## Remaining preprocessing sensitivity

The U-Net uses min/max scaling and can be sensitive to extreme pixels. The [relative K-means criterion](MODEL_CARD.md#umbra-separation) uses only each spot’s intensities. Gradients or outliers can generate apparent splits. Small cores can lose contrast through spatial averaging. Report the unsplit fraction by size and disc position.

## Geometry and field conventions

SSC adds the FITS observer Carrington longitude to Stonyhurst longitude. The [historical coordinate comparison](https://github.com/gyengen/SheffieldSolarCatalog/blob/ec0307afe2e93eb0370914c344f6f221621c9867/docs/VALIDATION.md) reported a difference of about 0.0134° at the tested centroids. This is a result for the earlier sample. Do not apply a constant correction to other observations. Record the observer and time convention when comparing catalogues.

The magnetic conversion uses a parallel-ray approximation at each pixel. The finite-distance `mu` field applies at the feature centroid. See the [projection equations](science/index.md#from-the-los-magnetogram-to-flux). Magnetic accuracy remains unverified, particularly near the limb and where fields are inclined.

## What remains to be tested

The [July walkthrough](gallery/index.md#real-hmi-observation) demonstrates one exposure. It cannot provide completeness, false-detection rates or population biases. Measure those separately against independent annotations across different spot sizes, viewing angles and active regions. Check how reference catalogues handle pores and shared penumbrae. Keep unresolved detections separate from missed detections.

The [verification results](../VERIFICATION.md#interpretation) distinguish controlled tests, checks on archived observations and untested capabilities. Use [local verification](../TESTING.md) to identify skipped tests on your machine.
