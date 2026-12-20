# Data dictionary

Schema 2.4 contains **70 feature columns**. Use [Parameters reference](PARAMETERS.md#3-outputs-columns-and-figure-styles) to choose which to export. The coverage table, region summaries, optional model tables and FITS extensions are separate products.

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

The full index holds every field. Public tables follow the [selected columns](PARAMETERS.md#3-outputs-columns-and-figure-styles). Empty CSV fields and SQL NULL mean unavailable. An actual measured zero remains zero.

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

See [surface area methodology](science/measurements.md#measure-the-surface-area) for equations, radius and numerical assumptions. Missing required geometry makes the affected estimator undefined. The SQLite metadata table records both method identifiers and the radius. FITS headers carry `AREAMETH`, `AREACOMP` and `AREARAD`. The public SQLite `features` view uses one continuum row per local feature. Select `whole_spot` when counting spots. Neither the two images nor the three masks are mutually exclusive partitions. IDs are local to an exposure and HARP. Overlapping HARPs can include shared detections, reported in the alignment metadata. No tracking across time is implied.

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

The [projection and flux equations](science/measurements.md#from-the-los-magnetogram-to-flux) apply to the estimated radial field. A mean has units of gauss and an integrated flux has units of maxwells.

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

For optional polarity separation, tilt and polarity inversion lines, see [`magnetic_structure`](#magnetic_structure). These diagnostics use the full rectangular patch, including quiet pixels.

### Optional model tables

When `extrapolation` is enabled, SSC writes three experimental model tables (`height_mm` is in megametres, Mm). Check model `quality_flags` separately from feature flags. See [Magnetic structure and potential fields](POTENTIAL.md) for the underlying equations and solver assumptions.

#### `magnetic_structure`

Calculated over the whole rectangular HARP footprint on the remapped photospheric grid, including quiet pixels.

- **Polarity inversion line (PIL):** Zero contour after Gaussian smoothing with σ = 1 Mm; length is the sum of contour segment lengths. Strong segments have smoothed horizontal gradient magnitude ≥ 50 G/Mm. Near-PIL flux sums unsigned radial flux within 15 Mm of rasterised strong segments (operational definitions, not the Schrijver R parameter).
- **Bipolar geometry:** `polarity_separation_mm` connects opposite polarity centres weighted by absolute field; `tilt_deg` is the undirected angle from local west towards north in [−90°, 90°) (undefined for unipolar regions).
- **Field & coverage:** `flux_imbalance` (signed/unsigned flux), mean absolute horizontal gradient of unsmoothed vertical field (`G/Mm`), grid centre in Stonyhurst degrees, resolution, and usable sample fractions.

#### `potential_field`

Each region has `spot_id` zero; other IDs match the label map. Sampling uses vertical columns above each remapped mask (do not sum region, whole spots, and nested components). The `basic` model preset selects `mean_bz`, `mean_bh`, `mean_b`, `unsigned_flux_mx`, and `energy_density`.

| Fields | Definition |
| --- | --- |
| mean_bz, mean_abs_bz, mean_bh, mean_b | Mean vertical, absolute vertical, horizontal magnitude and total magnitude in G |
| max_b, std_b | Maximum and population standard deviation of total field magnitude in G |
| positive_flux_mx, negative_flux_mx, signed_flux_mx, unsigned_flux_mx | Vertical flux through the selected horizontal footprint in Mx (negative contribution retains its sign) |
| flux_imbalance, polarity_separation_mm, mean_gradient_g_mm | Same definitions as on the photospheric grid, applied to each layer |
| inclination_deg | Mean acute angle to the local vertical, excluding zero vectors |
| energy_density, magnetic_pressure | Mean B²/(8π) in erg/cm³ or dyn/cm² in Gaussian cgs |
| potential_energy_erg | Cumulative potential energy in the sampled vertical column (trapezoidal integration from zero to each height; does not measure free energy or currents) |

#### `decay_index`

Samples mean horizontal field over pixels nearest the midpoints of photospheric PIL segments. The index is −d ln(mean Bh)/d ln(height) using three-point derivatives on the log-height grid (undefined at height 0; requires at least three consecutive positive heights with field above 10⁻¹⁰ G). `h10_mm`, `h15_mm`, and `h20_mm` record the first upward crossings of 1.0, 1.5, and 2.0, linearly interpolated in log height.

## Images and provenance

`model.harp_member_codes` records the accepted HMI bitmap values.
Each entry in `observations[].alignment.harps[]` reports `member_pixels` on
the aligned grid before continuum filtering. A `no_members` status means
the patch has no member pixels at this time. Its regional row still records
zero detections. Check this status before interpreting a zero as an observed
quiet region. The YOLO report records the same codes in `harp_member_codes`.

Regional FITS primary data contain the prepared cutout, units, WCS, time, NOAA, HARPNUM, inclusive zero-based ROI corners in the parent image and a processing history. Label extensions `WHOLE_SPOT`, `UMBRA` and `PENUMBRA_ONLY` use zero for background. `LAT` and `LON` store Stonyhurst degrees. The historical group attributes `penumbra` and `penumbra_mask` retain their whole-spot meaning. Prefer `group.label_mask("whole_spot")` or `group.penumbra_only_mask`.

The manifest records settings, source digest, method, checkpoint identity, query strings, FITS inventory, execution segments, flags, offsets, staged timings, output hashes and one entry per requested slot. The segment records Python, libraries, platform, thread settings, device information when available and numerical options. A file SHA-256 covers the original bytes. The source SHA-256 combines each installed SSC Python filename, a zero byte, the file bytes and a zero byte in sorted filename order. Timing fields are seconds. `segmentation` includes `prepare_and_align` and `inference`. Do not add a parent timer to its children.

## Export formats and directory layout

- **`csv`** — writes `catalog.csv` (feature rows) and optionally `regions.csv` (active-region summaries). Distribute `catalog_metadata.json` alongside CSV files to retain field definitions and provenance.
- **`sqlite`** — writes `catalog.sqlite` containing the `spots`, `regions`, `coverage`, and `metadata` tables plus a continuum-only `features` view.
- **`parquet`** — writes compressed `catalog.parquet` and `regions.parquet` tables with UTC timestamps (requires the optional `pyarrow` dependency: `pip install ".[parquet]"`).
- **`fits`** — writes per-region prepared continuum and magnetogram FITS cutouts alongside `WHOLE_SPOT`, `UMBRA`, `PENUMBRA_ONLY`, `LAT`, and `LON` extensions, preserving WCS and ROI headers.
- **`png` / `pdf`** — renders annotated region cutouts with whole-spot and umbral contours (and optional full-disc overviews when `full_disk=True`).
- **`html`** — creates a self-contained `report.html` summary with coverage, plots, and sample tables (up to 500 regional records, 200 image rows, 100 flagged/missing slots, and 20 illustrated records).

A streamed run directory (such as `research-july/`) contains both public exports and internal state:

```text
research-july/
├── catalog.csv                 # Feature measurement table (when csv selected)
├── regions.csv                 # Regional summary table (when include_regions=True)
├── catalog.sqlite              # Queryable SQLite export (when sqlite selected)
├── report.html                 # Standalone HTML summary (when html selected)
├── catalog_metadata.json       # Full manifest: definitions, coverage, SHA-256 digests
├── run_config.json             # Portable recipe for ssc.load_config() / ssc replay
├── METHODS.md                  # Auto-generated plain-text methods summary
├── CITATION.bib                # BibTeX entries for SSC and segmentation methods
├── products/                   # Immutable per-attempt image/FITS outputs
└── .ssc/
    └── index.sqlite            # Internal streaming index used by ssc.open_catalog() and resume
```

Keep the hidden `.ssc/` directory and raw FITS inputs (`data_dir`) with the run if you plan to reopen, resume, re-export, or verify the catalogue later.

