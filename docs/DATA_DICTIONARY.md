# Data dictionary

Schema 2.4 contains **70 feature columns**. Use [output selection](OUTPUTS.md) to choose which to export. The coverage table, region summaries, optional model tables and FITS extensions are separate products.

| Question | Where to look |
| --- | --- |
| Which exposure, region and feature? | [Identifiers](#measurement-rows) and [sampling](#sampling-and-coverage) |
| Where is the spot and how large is it? | [Position and geometry](#position-and-geometry) |
| Which cores share a parent? | [Morphology and structure](#morphology-and-structure) |
| How dark is it? | [Intensity and contrast](#intensity-and-contrast) |
| What does the magnetogram imply? | [Magnetic properties](#magnetic-properties) |
| Which results need review? | [Measurement quality](#measurement-quality) |
| Which quantities describe the entire region? | [Regional and model tables](#active-region-properties) |
| Where are the masks and inputs? | [Images and provenance](#images-and-provenance) |

Use `ssc.describe("area_msh")` for one definition or `ssc.describe()` for all available fields. Streamed manifests include `field_definitions` for the selected table columns and `method.measurement_status` for their evidence. Magnetic measurements, including all magnetogram statistics, fluxes, modelled fields and their derivatives, are experimental. Position and area have numerical tests conditional on the mask and WCS. Independent umbral boundary validation remains open.

An `unsplit` parent has only whole-spot measurements. Its `umbra_count` and `has_umbra` describe detected cores. A zero count cannot establish physical absence. Its `umbra_fraction` is missing. In FITS, `NUNSPLIT` gives the number of such parents, `UMBMETH` records K-means and `MAGSTAT` marks experimental magnetic data. An unsplit ID occurs in `WHOLE_SPOT` and neither subregion extension.

Each streamed catalogue has a run ID and a portable `catalog_metadata.json` matching [run.schema.json](../ssc/run.schema.json). All date/time values in the tables represent UTC. A bare timestamp is UTC. The manifest preserves original FITS time strings and records their scale conventions. A FITS `T_REC` with suffix `_TAI` denotes the nominal slot. `DATE-OBS` usually denotes exposure start. For the 1 July 2023 test, 12:00 TAI corresponds to 11:59:23 UTC and exposure began at 11:59:08.900 UTC. The difference was 14.1 seconds.

The `detections` section counts whole spots, unsplit parents and umbral components from the committed continuum rows only. Counts are per exposure and HARP. Repeated observations of one physical spot contribute repeatedly.

## Sampling and coverage

Requested slots are `start + i × cadence` before the exclusive end. SSC matches the nearest unused continuum record time within the lesser of 45 s and half the requested cadence. It pairs the nearest unused magnetogram by exposure time within the lesser of 60 s and half the cadence. Ties prefer earlier times. All bitmaps with the nearest HARP record time within `harp_tolerance_minutes` are eligible. A HARP can serve several observations. Only one record per HARPNUM per HARP time is used.

| Coverage state | Interpretation |
|---|---|
| `detections` | At least one measured spot |
| `no_spots` | Numbered region processed with no retained detections |
| `no_numbered_harp` | HARP files available but none has a NOAA number |
| `missing_continuum`, `missing_magnetogram`, `missing_harp` | Absent or unmatched input |
| `rejected_quality` | Conservative screening excluded one or more files |
| `failed` | Processing failed at the recorded stage |
| `pending` | Processing did not reach a final decision |

`coverage.slot` is the requested UTC timestamp. `actual` is the matched continuum exposure. `flags` is a JSON list of raw quality warnings. `stale=1` preserves a previous result privately after an unsuccessful retry. `stage` and `reason` describe failures. A finished execution can have incomplete coverage. The default `flag` policy records nonzero and unknown QUALITY and available nonzero ARM_QUAL. `strict` quality rejects those warnings. This is conservative screening, without an instrument-specific interpretation of each bit. Missing ARM_QUAL alone is allowed. Partial HARP lists can be indistinguishable from complete downloads without an independent JSOC record census.

## Measurement rows

The full index holds every field. Public tables follow the [selected columns](OUTPUTS.md). Empty CSV fields and SQL NULL mean unavailable. An actual measured zero remains zero.

| Fields | Definition |
| --- | --- |
| `spot_key` | Primary key made from feature_id and obs_type |
| `feature_id` | UTC exposure to microseconds, HARPNUM, NOAA, feature name and local spot_id, separated by slashes |
| `time`, `noaa`, `harpnum` | Continuum exposure UTC, NOAA region and HMI patch number |
| `obs_type` | `continuum` or `magnetogram` |
| `quantity`, `unit` | Limb-corrected continuum intensity, normally DN/s, or radial field estimated from line-of-sight data, normally G. Units come from BUNIT. Missing units read `unknown` |
| `feature` | `whole_spot` includes all cores. `umbra` identifies one connected core. For resolved parents `penumbra_only` subtracts every core from its parent, including when the remaining pixels are disconnected |
| `spot_id`, `parent_spot_id` | One-based local component ID and enclosing whole-spot ID. A penumbra-only row shares its parent ID. An empty difference mask has no row. |

Use `feature_id` to pair channels. A feature can have both a continuum and a magnetogram row. Use `spot_key` for one row, and include the run ID when combining catalogues. IDs do not track features between observations.

### Sampling within a mask

| Fields | Definition |
| --- | --- |
| `n_pixels`, `n_valid`, `valid_fraction` | Mask size, finite image samples and their ratio. The two observation types can have different valid counts |
| `sum`, `mean`, `min`, `max`, `std` | Finite pixel sum, arithmetic mean, minimum, maximum and population standard deviation in the row unit. A sum of field samples lacks the area factor required for flux. |

For a channel-specific mean, filter `catalog.measure()` by `obs_type`. The convenience call `catalog.spots(columns="all")` uses continuum statistics and joins magnetic diagnostics. Select `columns="magnetic"` for magnetic means.

### Position and geometry

| Fields | Definition |
| --- | --- |
| `x_px`, `y_px` | Unweighted centroid in zero-based full-disc pixels after rotation, x along columns and y along rows. |
| `x_arcsec`, `y_arcsec`, `r_arcsec` | Unweighted pixel centroid transformed to helioprojective coordinates and distance from map origin in arcseconds |
| `theta_deg` | Position angle from positive map x toward positive y, in degrees |
| `lat_deg`, `lcm_deg`, `lon_deg` | Stonyhurst latitude and longitude, then Carrington longitude modulo 360°, all in degrees |
| `area_deg2`, `area_msh`, `area_km2` | Full spherical Jacobian at pixel centres, expressed in square degrees, millionths of a solar hemisphere and square kilometres |
| `spherical_area_deg2`, `spherical_area_msh`, `spherical_area_km2` | Comparison `spherical_corners_v1` using two spherical triangles per pixel. Same units as the primary columns |
| `area_method` | Primary estimator identifier. New rows use `spherical_jacobian_v1`. Reading previously saved dev4 measurements adds the label `gradient_product_v1` without recalculating the values |
| `mu`, `limb_distance_arcsec` | Cosine of the centroid viewing angle from the observer distance and apparent separation, and observed angular radius minus centroid distance. |
| `area_disagreement` | Absolute fractional difference relative to the independent spherical-corner area. |

The Jacobian uses both angular derivatives along both image axes and the cosine of heliographic latitude. SSC uses centred differences in degrees per pixel, so the determinant has units of square degrees. Multiplication by (π/180)² gives steradians. The area conversion uses a radius of 695,700 km. One millionth of a solar hemisphere is 2π/1,000,000 steradians. A missing central coordinate or an invalid neighbour required for a derivative gives an undefined pixel area. Longitude is singular at an exact pole. The corner calculation requires four finite corners. Any missing geometric contribution leaves the total for that estimator undefined. The SQLite metadata table records both method identifiers and the radius. FITS headers carry `AREAMETH`, `AREACOMP` and `AREARAD`. The public SQLite `features` view uses one continuum row per local feature. Select `whole_spot` when counting spots. Neither the two images nor the three masks are mutually exclusive partitions. IDs are local to an exposure and HARP. Overlapping HARPs can include shared detections, reported in the alignment metadata. No tracking across time is implied.

### Morphology and structure

| Fields | Definition |
| --- | --- |
| `diameter_km` | Equivalent diameter of a circle of the same surface area, 2√(area_km2/π). |
| `perimeter_px`, `circularity` | Image-plane four-direction Crofton perimeter P including hole edges, and 4π times the pixel count divided by P². Digitisation can give values above one. |
| `eccentricity`, `orientation_deg` | Derived from the eigenvalues and principal axis of the image-plane pixel covariance. Angle increases from +x towards +y modulo 180°. An isotropic mask has undefined orientation. |
| `solidity`, `convexity` | Image-plane mask area divided by convex hull area, and hull perimeter divided by mask perimeter. Both perimeters use four-direction Crofton estimates. |
| `boundary_box_dimension` | Exploratory box-counting slope of the inner mask boundary on a dyadic pixel grid anchored at the local bounding box. Requires at least 16 pixels on the shorter side. This is a finite-resolution descriptor. |
| `umbra_count`, `has_umbra`, `umbra_fraction` | Number and presence of cores in the parent. The ratio of core surface area to whole-spot area is defined on resolved whole spots only. |

### Intensity and contrast

The reported `intensity_contrast` uses the background of the patch. The [15% segmentation criterion](MODEL_CARD.md#umbra-separation) uses the brighter cluster within one whole spot. Applying a cut to the catalogue column will therefore give a different selection.

| Fields | Definition |
| --- | --- |
| `background_intensity`, `intensity_contrast` | Local quiet-Sun proxy using the median positive finite continuum outside retained spots in the rectangular HARP cutout. Contrast is mean intensity divided by that median minus one. Other activity in the cutout can bias this proxy. |
| `boundary_intensity` | Mean corrected intensity over umbral pixels with a four-connected penumbral neighbour, in the continuum image unit. |
| `intensity_skewness`, `intensity_excess_kurtosis` | Standardised third and fourth population moments of corrected continuum intensity, subtracting three from the fourth. Requires at least four finite samples and nonzero variance. |

### Magnetic properties

The [projection and flux equations](science/index.md#from-the-los-magnetogram-to-flux) apply to the estimated radial field. A mean has units of gauss and an integrated flux has units of maxwells.

| Fields | Definition |
| --- | --- |
| `positive_flux_mx`, `negative_flux_mx` | Sum positive and negative radial field contributions separately. Negative flux retains its sign. Each sample in gauss is multiplied by its magnetogram surface area in km² and by 10¹⁰ cm²/km². |
| `signed_flux_mx`, `unsigned_flux_mx` | Positive plus negative, and positive minus negative, respectively. Only complete masks with recognised field units yield flux. These are radial estimates from line-of-sight observations. |
| `flux_valid_fraction` | Fraction of the mask's surface area with usable magnetic samples. Unknown geometry or units give a missing value. |
| `magnetic_x_px`, `magnetic_y_px` | Centroid weighted by absolute magnetic flux in the same full-disc pixels. Undefined for zero unsigned flux. |
| `flux_imbalance`, `centroid_offset_px` | Signed divided by unsigned magnetic flux, and image-plane distance between the geometric and absolute-flux centroids. Both require nonzero unsigned flux. |
| `boundary_field_g` | Mean absolute estimated radial field in G over umbral pixels with a four-connected penumbral neighbour. Excludes edges against quiet Sun. |
| `field_skewness`, `field_excess_kurtosis` | Standardised third and fourth population moments of signed estimated radial field, subtracting three from the fourth. Requires at least four finite samples and nonzero variance. |

### Measurement quality

| Fields | Definition |
| --- | --- |
| `touches_boundary` | 1 when the mask reaches any edge of the rectangular cutout, otherwise 0. An internal HARP membership boundary can truncate a mask without triggering this flag. |
| `nn_mean_probability`, `nn_boundary_probability` | Outer U-Net score averaged over the mask and over the inner pixel boundary using a four-connected erosion. These are uncalibrated whole-spot diagnostics even on umbral rows. Synthetic runs have no scores. Read persisted scores from the measurement table. Recomputing from saved labels alone cannot recover the network output. |
| `quality_flags` | Pipe-separated feature warnings or ok. Flags retain the measurement. |

Warnings include near_limb (μ below 0.3 or unavailable), area_mismatch (fraction above 0.01), missing_geometry, cutout_edge, missing_samples, no_background, unsplit, legacy no_umbra, flux_unavailable and overlapping_harp. These thresholds are screening choices, not instrument uncertainty estimates. All records in a HARP sharing any detected pixels receive the overlap flag. A mask touching only the interior bitmap boundary may still be truncated.

### Active-region properties

Regional totals use only whole-spot continuum areas and whole-spot magnetic fluxes, with counts of distinct local spots and cores from continuum rows. Any unavailable contribution makes the corresponding total unavailable. A quiet patch has zero detected spot area and flux, which says nothing about the magnetic field outside spots. Regional quality combines all feature warnings. Never add regional totals across overlapping HARPs without resolving shared pixels.

For optional polarity separation, tilt and polarity inversion lines, see [magnetic structure](POTENTIAL.md#magnetic_structure). These diagnostics use the full rectangular patch, including quiet pixels.

### Optional model tables

| Table | What one row describes |
| --- | --- |
| [magnetic_structure](POTENTIAL.md#magnetic_structure) | Remapped photospheric patch, including non-spot pixels |
| [potential_field](POTENTIAL.md#potential_field) | A region or feature footprint at one height |
| [decay_index](POTENTIAL.md#decay_index) | Horizontal field decay above the polarity inversion line at one height |

In these tables `height_mm` is in megametres (Mm). Check model flags separately from feature flags. See the [height profile example](gallery/modelling.md).

## Images and provenance

`model.harp_member_codes` records the accepted HMI bitmap values.
Each entry in `observations[].alignment.harps[]` reports `member_pixels` on
the aligned grid before continuum filtering. A `no_members` status means
the patch has no member pixels at this time. Its regional row still records
zero detections. Check this status before interpreting a zero as an observed
quiet region. The YOLO report records the same codes in `harp_member_codes`.

Regional FITS primary data contain the prepared cutout, units, WCS, time, NOAA, HARPNUM, inclusive zero-based ROI corners in the parent image and a processing history. Label extensions `WHOLE_SPOT`, `UMBRA` and `PENUMBRA_ONLY` use zero for background. `LAT` and `LON` store Stonyhurst degrees. The historical group attributes `penumbra` and `penumbra_mask` retain their whole-spot meaning. Prefer `group.label_mask("whole_spot")` or `group.penumbra_only_mask`.

The manifest records settings, source digest, method, checkpoint identity, query strings, FITS inventory, execution segments, flags, offsets, staged timings, output hashes and one entry per requested slot. The segment records Python, libraries, platform, thread settings, device information when available and numerical options. A file SHA-256 covers the original bytes. The source SHA-256 combines each installed SSC Python filename, a zero byte, the file bytes and a zero byte in sorted filename order. Timing fields are seconds. `segmentation` includes `prepare_and_align` and `inference`. Do not add a parent timer to its children.

