# Historical source review for 0.2.0.dev1

This historical note describes an earlier algorithm. Consult the current [model card](MODEL_CARD.md) for the K-means release preview.

The subsequent alignment and test changes are in [ALIGNMENT.md](ALIGNMENT.md).

This is a static review. The changes have no measured accuracy or performance claim.

## Changes affecting results

- The previous download query attached a TAI suffix to the input clock time.
  The public convention is now UTC. Astropy converts the query start to TAI
  and converts explicitly marked TAI patch times and map dates to UTC.
  Unsuffixed patch times are assumed UTC. Check real JSOC headers for this assumption.
- The old radial-field projection sampled between rounded image corners,
  including an endpoint outside the array. The revision transforms each
  pixel centre using the map WCS in strips of 128 rows. The magnetic field
  is still an estimate under a radial-field assumption.
- The old longitude unwrap could propagate an off-disk NaN along a row.
  The code now differentiates Stonyhurst coordinates locally. A missing
  area contribution produces a missing total. A feature without any finite
  intensity or field samples has missing statistics, including its sum.
- Contours used to be rasterised again for measurements. This could fill
  holes, omit a component touching a corner or disagree with the raw mask.
  Eight-connected components now supply pixel IDs directly. A one-pixel
  background border closes display outlines. The contour area must exceed
  one square pixel. MSnakes uses all retained finite spot pixels in a HARP
  together for its one-sigma threshold. Outliers within that set still matter.
- For each time, NOAA number and image type, join an umbra's parent_spot_id
  to the penumbra row's spot_id. Several cores can share a whole spot.
  The penumbra row includes umbra pixels. Adding those two areas double counts
  the core. IDs are local to one observation and do not track solar rotation.

## Reproducibility and operations

Use a fresh output directory per analysis. SQLite adds columns transactionally,
retains old rows and updates matching keys. It cannot infer which historical
spots disappeared on a rerun. Incompatible primary keys or column types now
raise an error. A single export with duplicate keys is rejected.
Strict mode also propagates measurement and region writing errors.
The model cache now includes the checkpoint digest. Loading requires
weights-only deserialisation. The model architecture and fixed settings remain
unchanged. The README now describes the existing cosine blend.

## Priorities before scientific release

1. Verify registration on paired HMI files including off-centre and near-limb
   examples. Compare HARP corners and bitmap pixels against the rotated map
   WCS. The current zero/180 degree treatment cannot represent arbitrary roll.
   Confirm the FITS pixel origin and whether rotation changes the 4096 grid.
   Check continuum and magnetogram alignment separately. Identical shapes
   do not prove that a mask covers the same solar coordinates.
2. Benchmark areas against spherical pixel-corner polygons over a range of
   latitudes and disk positions. The gradient product omits cross derivatives
   and the cosine latitude factor in the spherical area element. Quantify
   the bias before replacing the method or comparing historical catalogues.
3. Validate the actual checkpoint against labelled whole spots and cores.
   Compare seam pixels separately, inspect multiple cores per spot and check
   sensitivity to outliers and zero-filled missing input samples. Evaluate
   per-spot thresholds alongside the current pooled HARP threshold.
4. Replace obsolete API tests and add regression cases for UTC conversion,
   corner-touching masks, holes, parent IDs, missing values and database migration.
   Pin the validated environment, publish the checkpoint digest and licence,
   and record input record IDs, quality flags, failed regions and run settings
   in a separate manifest per run. Current metadata covers only part of this.
