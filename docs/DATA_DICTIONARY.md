# 3. Data dictionary

Schema 2.5 defines **69 feature columns**, active-region summaries, coverage diagnostics, optional potential-field model tables, and FITS image extensions. Use `ssc.describe("area_msh")` for one definition or `ssc.describe()` for all fields in Python.

| Question | Where to look |
| --- | --- |
| Which preset should I pass to `columns=`? | [Column presets](#column-presets) |
| Which slots succeeded, skipped, or failed? | [Sampling and coverage](#sampling-and-coverage) |
| Which exposure, region, and feature? | [Identifiers](#measurement-rows) |
| Where is the spot and how large is it? | [Position and geometry](#position-and-geometry) |
| Which cores share a parent? | [Morphology and structure](#morphology-and-structure) |
| How dark is it? | [Intensity and contrast](#intensity-and-contrast) |
| What does the magnetogram imply? | [Magnetic properties](#magnetic-properties) |
| Which results need review? | [Measurement quality](#measurement-quality) |
| What summarises an entire active region or field model? | [Active-region properties](#active-region-properties) and [Optional model tables](#optional-model-tables) |
| Where are masks, FITS headers, and exported files? | [Images and provenance](#images-and-provenance) and [Export formats and directory layout](#export-formats-and-directory-layout) |

> **Evidence status:** Position, area, and photospheric LOS-derived magnetic arithmetic are numerically verified conditional on the mask and WCS (see [Parameter verification](verification/parameters.md)); independent umbral boundary validation remains open, and radial-field conversion (`B_LOS / p`) carries viewing-angle caveats (`mu >= 0.8` recommended). Optional **potential-field extrapolation** products (`magnetic_structure`, `potential_field`, `decay_index`) are **experimental**. *(For schema compatibility across `0.4.x`, existing runtime headers and `catalog_metadata.json` still write `MAGSTAT="experimental"` and `measurement_status.magnetic="experimental"`.)*

## Column presets

The streaming index (`.ssc/index.sqlite`) always stores all 69 feature columns. Passing `columns=` selects which columns are written to `catalog.csv`, `catalog.sqlite`, `catalog.parquet`, and `report.html` (identifiers and `area_method` are always retained; pass `"all"` for all 69 columns, or pass an explicit list of column names).

| Preset | Count | Included columns |
| --- | ---: | --- |
| `"basic"` *(default)* | 13 | `time`, `noaa`, `harpnum`, `feature`, `spot_id`, `obs_type`, `area_msh`, `area_km2`, `lat_deg`, `lon_deg`, `unsigned_flux_mx`, `quality_flags`, `area_method` |
| `"morphology"` | 24 | Identifiers + `area_msh`, `diameter_km`, `perimeter_px`, `circularity`, `eccentricity`, `orientation_deg`, `x_px`, `y_px`, `umbra_count`, `umbra_fraction`, `solidity`, `convexity`, `intensity_contrast`, `boundary_intensity`, `intensity_skewness`, `intensity_excess_kurtosis`, `quality_flags`, `area_method` |
| `"magnetic"` | 23 | Identifiers + `area_msh`, `mean`, `unit`, `positive_flux_mx`, `negative_flux_mx`, `signed_flux_mx`, `unsigned_flux_mx`, `flux_valid_fraction`, `magnetic_x_px`, `magnetic_y_px`, `flux_imbalance`, `centroid_offset_px`, `boundary_field_g`, `field_skewness`, `field_excess_kurtosis`, `quality_flags`, `area_method` |
| `"quality"` | 16 | Identifiers + `valid_fraction`, `mu`, `limb_distance_arcsec`, `touches_boundary`, `has_umbra`, `area_disagreement`, `nn_mean_probability`, `nn_boundary_probability`, `quality_flags`, `area_method` |

## Sampling and coverage

All date/time values in SSC tables are **UTC** (a bare timestamp is UTC). In HMI FITS headers, `T_REC` (with suffix `_TAI`) marks the nominal cadence slot, whereas `DATE-OBS` marks exposure start. For the 1 July 2023 reference slot, `12:00:00 TAI` equals `11:59:23 UTC` and exposure started at `11:59:08.900 UTC` (14.1 seconds earlier).

Requested slots are `start + i × cadence` before the exclusive `end`. SSC matches the nearest unused continuum record within `min(45 s, cadence / 2)`, pairs the nearest unused magnetogram within `min(60 s, cadence / 2)` (ties prefer earlier times), and selects all HARP bitmaps at the nearest HARP time within `harp_tolerance_minutes` (one record per `HARPNUM`).

| Coverage state | Interpretation |
| --- | --- |
| `detections` | At least one measured spot |
| `no_spots` | Numbered region processed with no retained detections |
| `no_numbered_harp` | HARP files available with none numbered, or (in SSC `0.4.5+`) verified zero HARPs on valid `hmi.M_720s` (`QUALITY == 0`) |
| `missing_continuum`, `missing_magnetogram`, `missing_harp` | Absent or unmatched input |
| `rejected_quality` | Conservative header screening excluded one or more files |
| `failed` | Processing failed at the recorded stage |
| `pending` | Processing did not reach a final decision |

Coverage rows record these diagnostic fields:

- **Timestamp columns:** In SQLite `coverage` and `coverage.csv` (written by `CatalogIndex.export()`), the columns are named `slot` (requested UTC) and `actual` (matched continuum exposure). In Python, `catalog.coverage()` renames them to `requested_utc` and `time_utc` and appends `regions`, `measurements`, and `device`.
- **`flags`:** JSON list of HMI FITS header warnings. The default `quality="flag"` policy records nonzero or unknown `QUALITY` and nonzero `ARM_QUAL`; `quality="strict"` rejects those slots as `rejected_quality` (missing `ARM_QUAL` alone is allowed).
- **`stage` / `reason` / `stale`:** Failure stage and message (`catalog_metadata.json` stores `reason` as `error`). `stale=1` preserves a prior result after an unsuccessful retry.
- **HARP completeness:** Partial HARP lists can be indistinguishable from complete downloads without an independent JSOC record census.

## Measurement rows

Public tables follow the selected `columns` preset (see [2. Parameters reference](PARAMETERS.md#3-outputs-columns-figures-and-modelling)). Empty CSV fields and SQL `NULL` mean unavailable; an actual measured zero remains `0`.

| Fields | Definition |
| --- | --- |
| `spot_key` | Primary key made from `feature_id` and `obs_type`. |
| `feature_id` | UTC exposure to microseconds with trailing `Z`, `HARPNUM`, `NOAA`, feature name, and local `spot_id`, separated by slashes (e.g. `2023-07-01T11:59:08.900000Z/9729/13354/whole_spot/1`). |
| `time`, `noaa`, `harpnum` | Continuum exposure UTC (`DATE-OBS`), NOAA active-region number, and HMI HARP number. |
| `obs_type` | `"continuum"` or `"magnetogram"`. |
| `quantity`, `unit` | `"corrected_continuum"` (normally `DN/s`) or `"radial_field_estimate"` (normally `G`). Units come from FITS `BUNIT` (`"unknown"` when absent). |
| `feature` | `"whole_spot"` includes all cores; `"umbra"` identifies one connected core; for resolved parents, `"penumbra_only"` subtracts every core from its parent (even if remaining pixels are disconnected). |
| `spot_id`, `parent_spot_id` | One-based local component ID and enclosing whole-spot ID. A `penumbra_only` row shares its parent ID; an empty difference mask has no row. |

Use `feature_id` to pair channels (each feature can have both a continuum and a magnetogram row). Use `spot_key` for one row, and include `run_id` when merging separate catalogues. IDs are local to one exposure and HARP and do not track features across time.

### Sampling within a mask

| Fields | Definition |
| --- | --- |
| `n_pixels`, `n_valid`, `valid_fraction` | Mask pixel count, finite image samples, and their ratio. Continuum and magnetogram rows can have different valid counts. |
| `sum`, `mean`, `min`, `max`, `std` | Finite pixel sum, arithmetic mean, minimum, maximum, and population standard deviation in the row unit. A sum of magnetic field samples lacks the area factor required for flux. |

For a channel-specific mean, filter `catalog.measure()` by `obs_type`. The convenience method `catalog.spots(columns="all")` uses continuum statistics and joins magnetic flux diagnostics; pass `columns="magnetic"` to read magnetogram `mean` and `unit`.

### Position and geometry

| Fields | Definition |
| --- | --- |
| `x_px`, `y_px` | Unweighted centroid in zero-based full-disc pixels after north-up rotation (`x` along columns, `y` along rows). |
| `x_arcsec`, `y_arcsec`, `r_arcsec` | Unweighted pixel centroid in helioprojective coordinates and radial distance from disc centre in arcseconds. |
| `theta_deg` | Position angle from positive map `x` towards positive `y`, in degrees. |
| `lat_deg`, `lcm_deg`, `lon_deg` | Stonyhurst latitude, Stonyhurst longitude (relative to central meridian), and Carrington longitude modulo 360°, in degrees. |
| `area_deg2`, `area_msh`, `area_km2` | Full spherical Jacobian area at pixel centres in square degrees, millionths of a solar hemisphere (MSH), and km². |
| `spherical_area_deg2`, `spherical_area_msh`, `spherical_area_km2` | Comparison `spherical_corners_v1` area using two spherical triangles per pixel (same units). |
| `area_method` | Primary area estimator identifier (`"spherical_jacobian_v1"` for current runs; legacy pre-Jacobian runs are labelled `"gradient_product_v1"` without recalculating values). |
| `mu`, `limb_distance_arcsec` | Cosine of the centroid viewing angle from observer distance and apparent separation, and observed angular solar radius minus centroid distance. |
| `area_disagreement` | Absolute fractional difference between `area_msh` and `spherical_area_msh`. |

Key geometry conventions:

- **Equations and radius:** See [3. Area, coordinates, and magnetic flux](science/measurements.md#measure-the-surface-area). Missing geometry makes the affected estimator undefined.
- **Metadata headers:** SQLite `metadata` stores both estimator identifiers and solar radius; FITS headers carry `AREAMETH`, `AREACOMP`, and `AREARAD`.
- **Counting features without double counting:** Neither the two channels (`continuum`, `magnetogram`) nor the three masks (`whole_spot`, `umbra`, `penumbra_only`) are mutually exclusive. Filter to `feature == "whole_spot"` on continuum rows (or use `catalog.spots()` / the SQLite `features` view) when counting spots.
- **No cross-time tracking:** `spot_id` is local to one exposure and HARP. Overlapping HARPs can share detections (flagged in alignment metadata and `quality_flags`).

### Morphology and structure

| Fields | Definition |
| --- | --- |
| `diameter_km` | Equivalent diameter of a circle with the same surface area: $2\sqrt{\text{area\_km2}/\pi}$. |
| `perimeter_px`, `circularity` | Image-plane four-direction Crofton perimeter $P$ (including hole edges) and $4\pi N / P^2$ (pixel digitisation can yield values above 1). |
| `eccentricity`, `orientation_deg` | Derived from the eigenvalues and principal axis of image-plane pixel covariance (`orientation_deg` increases from `+x` towards `+y` modulo 180°; undefined for isotropic masks). |
| `solidity`, `convexity` | Image-plane mask area divided by convex hull area, and convex hull perimeter divided by mask perimeter (four-direction Crofton perimeters). |
| `umbra_count`, `has_umbra`, `umbra_fraction` | Number and presence of detected cores in the parent, and ratio of umbral surface area to whole-spot area. An `unsplit` parent has only whole-spot rows, `umbra_count == 0`, and missing `umbra_fraction` (zero count does not prove physical absence). |

### Intensity and contrast

`intensity_contrast` is measured relative to the local quiet-Sun background of the HARP cutout, whereas the [15% umbral separation criterion](MODEL_CARD.md#umbra-separation) compares clusters *inside* each individual whole spot. Thresholding `intensity_contrast` therefore gives a different selection.

| Fields | Definition |
| --- | --- |
| `background_intensity`, `intensity_contrast` | Local quiet-Sun proxy (median positive finite continuum outside retained spots in the HARP cutout) and `(mean / background_intensity) - 1`. Nearby activity in the cutout can bias this proxy. |
| `boundary_intensity` | Mean corrected continuum intensity over umbral pixels with a four-connected penumbral neighbour. |
| `intensity_skewness`, `intensity_excess_kurtosis` | Standardised third and fourth population moments of corrected continuum intensity (excess kurtosis subtracts 3; requires ≥ 4 finite samples and nonzero variance). |

### Magnetic properties

These quantities apply to the estimated radial field derived from co-aligned HMI line-of-sight magnetograms (`B_LOS / p`; see [3. Area, coordinates, and magnetic flux](science/measurements.md#from-the-los-magnetogram-to-flux) for continuum-mask and viewing-angle caveats, `mu >= 0.8` recommended). Means are in gauss (G) and integrated fluxes are in maxwells (Mx). *(Runtime `0.4.x` headers still record `MAGSTAT="experimental"` for schema compatibility.)*

| Fields | Definition |
| --- | --- |
| `positive_flux_mx`, `negative_flux_mx` | Integrated positive and negative radial magnetic flux separately (negative flux retains its negative sign; each pixel in G is multiplied by area in km² and $10^{10}\,\text{cm}^2/\text{km}^2$). |
| `signed_flux_mx`, `unsigned_flux_mx` | Positive plus negative flux, and positive minus negative flux, respectively. Only complete masks with recognised units yield flux. |
| `flux_valid_fraction` | Fraction of the mask's surface area with usable magnetic samples. |
| `magnetic_x_px`, `magnetic_y_px` | Centroid weighted by absolute magnetic flux in full-disc pixels (undefined when unsigned flux is zero). |
| `flux_imbalance`, `centroid_offset_px` | Signed divided by unsigned magnetic flux, and image-plane distance between geometric and absolute-flux centroids (both require nonzero unsigned flux). |
| `boundary_field_g` | Mean absolute estimated radial field (G) over umbral pixels with a four-connected penumbral neighbour (excludes edges against quiet Sun). |
| `field_skewness`, `field_excess_kurtosis` | Standardised third and fourth population moments of signed estimated radial field (requires ≥ 4 finite samples and nonzero variance). |

### Measurement quality

| Fields | Definition |
| --- | --- |
| `touches_boundary` | `1` when the mask reaches any edge of the rectangular HARP cutout, otherwise `0`. An internal HARP bitmap boundary can truncate a mask without setting this flag. |
| `nn_mean_probability`, `nn_boundary_probability` | Mean U-Net probability over the mask and over its four-connected inner boundary. Uncalibrated whole-spot diagnostics (absent on synthetic runs; must be read from the saved table rather than recomputed from labels). |
| `quality_flags` | Pipe-separated feature warnings or `"ok"`. Flags retain the measurement. |

Possible feature `quality_flags` values (all are screening choices, not instrument uncertainty estimates):

- `ok`: no feature-level warnings triggered.
- `near_limb`: centroid $\mu < 0.3$ or unavailable.
- `area_mismatch`: `area_disagreement > 0.01`.
- `missing_geometry`: WCS/area coordinates unavailable for part or all of the mask.
- `cutout_edge`: mask touches the rectangular cutout edge.
- `missing_samples`: non-finite image pixels inside the mask.
- `no_background`: quiet-Sun background proxy could not be estimated.
- `unsplit`: whole spot did not meet the 15% relative umbral contrast criterion (only whole-spot rows exist).
- `no_umbra`: legacy flag retained for older catalogues.
- `flux_unavailable`: incomplete magnetic samples or unknown field units prevented flux integration.
- `overlapping_harp`: HARP shares detected pixels with another numbered HARP.

### Active-region properties

The `regions` table (`catalog.regions()`, `regions.csv`, `regions.parquet`, and SQLite `regions`) stores one row per exposure, NOAA number, and HARP, including quiet patches with zero detected spots. Totals sum **whole-spot** continuum areas and magnetic fluxes only; any unavailable contribution makes the total unavailable. Exported `regions.csv`/`regions.parquet` subset area and flux columns according to your `columns` selection.

| Fields | Definition |
| --- | --- |
| `time`, `noaa`, `harpnum` | Continuum exposure UTC, NOAA active-region number, and HARP number. |
| `spots`, `umbrae` | Count of retained whole spots and umbral cores from continuum rows (`0` on quiet regions). |
| `area_msh` | Total whole-spot surface area in MSH. |
| `positive_flux_mx`, `negative_flux_mx`, `signed_flux_mx`, `unsigned_flux_mx` | Summed whole-spot radial magnetic fluxes in Mx. |
| `quality_flags` | Combined feature warnings across the region, plus `"no_spots"` (quiet patch) or `"unassessed"`. |

Never sum regional totals across overlapping HARPs without resolving shared pixels. For optional polarity separation, tilt, and polarity inversion lines across the full rectangular patch, see [`magnetic_structure`](#magnetic_structure).

#### Enriched active-region table (`regions_enriched`)

Added in `ssc 0.4.3`, `regions_enriched` (`catalog.regions_enriched()`, `regions_enriched.csv`, `regions_enriched.parquet`, and SQLite `regions_enriched`) stores one 28-column row per exposure, NOAA number, and HARP alongside the unchanged `regions` table. It aggregates disjoint `whole_spot` continuum rows for counts, areas, geometry, and contrast, joins `whole_spot` magnetogram rows on `feature_id` for magnetic flux and `mean_field_g`, and keeps quiet patches (`spots == 0`) with `NULL` geometry, ratios, and centroid bounds. All 28 columns are always exported when `include_regions=True`, regardless of the `columns` preset.

| Fields | Definition |
| --- | --- |
| `time`, `noaa`, `harpnum` | Continuum exposure UTC, NOAA active-region number, and HARP number. |
| `spots`, `umbrae`, `unsplit_spots` | Counts of retained whole spots, umbral cores, and whole spots flagged `unsplit` (did not meet the 15% relative umbral contrast criterion). |
| `area_msh`, `area_km2` | Total whole-spot surface area in MSH and km² (`0` on quiet regions; `NULL` if any spot area is unavailable). |
| `largest_spot_fraction` | Area of the largest whole spot divided by total whole-spot area (`NULL` when `spots == 0` or total area is unavailable/zero). |
| `positive_flux_mx`, `negative_flux_mx`, `signed_flux_mx`, `unsigned_flux_mx` | Summed whole-spot radial magnetic fluxes in Mx from magnetogram rows (`NULL` if any contribution is unavailable). |
| `flux_imbalance` | `signed_flux_mx / unsigned_flux_mx` (`NULL` when `unsigned_flux_mx` is zero or unavailable). |
| `x_arcsec`, `y_arcsec`, `r_arcsec` | Area-weighted whole-spot helioprojective centroid and projected distance `hypot(x_arcsec, y_arcsec)` in arcsec. |
| `lat_deg`, `lcm_deg`, `lon_deg`, `mu_aw` | Area-weighted Stonyhurst latitude, Stonyhurst longitude, circular mean Carrington longitude in `[0, 360)`, and viewing-angle cosine $\mu$. |
| `x_arcsec_min`, `x_arcsec_max`, `y_arcsec_min`, `y_arcsec_max` | Whole-spot **centroid spread** bounds in arcsec (not outer penumbral pixel edges). |
| `contrast_aw` | Area-weighted mean whole-spot `intensity_contrast`. |
| `mean_field_g` | Area-weighted mean magnetogram radial field estimate in G across whole spots. |
| `quality_flags` | Combined feature warnings across the region, plus `"no_spots"` (quiet patch) or `"unassessed"`. |

*(For archives generated with `ssc <= 0.4.2`, [`explorer/scripts/enrich_regions.py`](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/explorer/scripts/enrich_regions.py) builds the same 28-column `regions_enriched.parquet` post-run.)*

### Optional model tables

When `extrapolation` is enabled, SSC writes three **experimental** model tables (`height_mm` is in megametres, Mm). Inspect model `quality_flags` separately from feature flags. See [4. Magnetic structure and potential fields](POTENTIAL.md) for the equations, solver assumptions, and all 12 model `quality_flags` (`overlapping_harp`, `incomplete_boundary`, `partial_context`, `wide_planar_domain`, `flux_imbalance`, `model_withheld`, `limited_context`, `curvature`, `unresolved_footprint`, `crossing_limited`, `no_pil`, `undefined_index`).

#### `magnetic_structure`

Calculated on the remapped photospheric grid inside the HARP footprint. Active PIL, polarity-centroid, and active-region flux diagnostics use the mesoscale active-flux mask ($\lvert B_{\text{smooth}}\rvert \ge 100\,\text{G}$ after $\sigma = 5\,\text{Mm}$ Gaussian smoothing) so quiet-Sun noise outside the group does not contaminate them.

| Fields | Definition |
| --- | --- |
| `time`, `noaa`, `harpnum` | Exposure UTC, NOAA active-region number, and HARP number. |
| `pil_length_mm`, `strong_pil_length_mm` | Active-region polarity inversion line (PIL) contour length (zero contour of $\sigma = 5\,\text{Mm}$ smoothed $B_z$ inside the convex hull of opposite active polarities with $\lvert B_{\text{smooth}}\rvert \ge 100\,\text{G}$) and length of fine-scale strong segments ($\sigma = 1\,\text{Mm}$, $\lvert\nabla_h B_z\rvert \ge 50\,\text{G/Mm}$). |
| `near_strong_pil_flux_mx` | Unsigned radial flux within 15 Mm of rasterised strong PIL segments (operational metric, not the Schrijver $R$ parameter). |
| `active_positive_flux_mx`, `active_negative_flux_mx`, `active_signed_flux_mx`, `active_unsigned_flux_mx` | Photospheric radial magnetic flux in Mx integrated from unsmoothed $B_z$ strictly within the mesoscale active-flux mask ($\lvert B_{\text{smooth}}\rvert \ge 100\,\text{G}$ after $\sigma = 5\,\text{Mm}$ Gaussian smoothing; negative contribution retains its sign), excluding quiet-Sun background. Prefer `active_unsigned_flux_mx` over unthresholded `potential_field.unsigned_flux_mx` when measuring total photospheric active-region flux. |
| `tilt_deg`, `polarity_separation_mm` | Undirected bipolar tilt from local west towards north in $[-90^\circ, 90^\circ)$ and distance between opposite-polarity flux-weighted centroids on unsmoothed $B_z$ within the $\lvert B_{\text{smooth}}\rvert \ge 100\,\text{G}$ active mask (undefined for unipolar or quiet-Sun patches). |
| `flux_imbalance`, `domain_imbalance` | Signed/unsigned flux imbalance over the full HARP footprint and over the full padded model domain. |
| `mean_gradient_g_mm` | Mean horizontal gradient magnitude of the unsmoothed vertical field in G/Mm. |
| `valid_fraction`, `context_fraction` | Usable boundary pixel fraction inside the region footprint and across the full remapped model boundary (footprint plus surrounding context margin), respectively. |
| `latitude_deg`, `longitude_deg`, `step_mm` | Remapped grid centre (Stonyhurst degrees) and pixel spacing (0.5 Mm). |
| `device`, `quality_flags` | Solver device (`"cpu"` or `"cuda:N"`) and pipe-separated model warnings. |

#### `potential_field`

Each region has `spot_id == 0`; feature IDs match the label map. Sampling uses vertical columns above each remapped mask (do not sum region, whole spots, and nested components). The `"basic"` model preset selects `mean_bz`, `mean_bh`, `mean_b`, `unsigned_flux_mx`, and `energy_density`.

| Fields | Definition |
| --- | --- |
| `time`, `noaa`, `harpnum`, `feature`, `spot_id` | Exposure UTC, active-region IDs, target (`"region"`, `"whole_spot"`, `"umbra"`, `"penumbra_only"`), and local ID (`0` for region). |
| `height_mm`, `n_pixels` | Extrapolation height in Mm and number of remapped pixels in the target footprint. |
| `mean_bz`, `mean_abs_bz`, `mean_bh`, `mean_b` | Mean vertical, absolute vertical, horizontal magnitude, and total field magnitude in G. |
| `max_b`, `std_b` | Maximum and population standard deviation of total field magnitude in G. |
| `positive_flux_mx`, `negative_flux_mx`, `signed_flux_mx`, `unsigned_flux_mx` | Unthresholded vertical flux through the fixed horizontal footprint at height `height_mm` in Mx (negative contribution retains its sign). For `feature="region"` at $h = 0$, this includes quiet-Sun background across the rectangular HARP box; use `magnetic_structure.active_unsigned_flux_mx` for active-region photospheric flux. |
| `flux_imbalance`, `polarity_separation_mm`, `mean_gradient_g_mm` | Flux imbalance, unthresholded opposite-polarity centroid separation, and mean horizontal gradient evaluated over the target footprint at each height. |
| `inclination_deg` | Mean acute angle to the local vertical, excluding zero vectors. |
| `energy_density`, `magnetic_pressure` | Mean $B^2/(8\pi)$ in $\text{erg/cm}^3$ or $\text{dyn/cm}^2$ (Gaussian cgs). |
| `potential_energy_erg` | Cumulative potential energy in the vertical column (trapezoidal integral from height `0`; does not measure free energy or electric currents). |
| `device`, `quality_flags` | Solver device and pipe-separated model warnings. |

#### `decay_index`

Samples mean horizontal field over pixels nearest the midpoints of active photospheric PIL segments. The decay index is $n(h) = -\mathrm{d}\ln(\overline{B}_h)/\mathrm{d}\ln h$ using three-point derivatives on the log-height grid (undefined at $h = 0$; requires at least three consecutive positive heights with $\overline{B}_h > 10^{-10}\,\text{G}$).

| Fields | Definition |
| --- | --- |
| `time`, `noaa`, `harpnum`, `height_mm` | Exposure UTC, active-region IDs, and extrapolation height in Mm. |
| `pil_mean_bh`, `decay_index` | Mean horizontal field (G) along photospheric PIL midpoints and local decay index $n(h)$. |
| `h10_mm`, `h15_mm`, `h20_mm` | First upward heights (Mm) where $n(h)$ crosses 1.0, 1.5, and 2.0 (linearly interpolated in log height). |
| `device`, `quality_flags` | Solver device and pipe-separated model warnings. |

## Images and provenance

- **FITS cutouts and labels:** Regional FITS primary data contain the prepared cutout, units, WCS, time, NOAA, `HARPNUM`, inclusive zero-based ROI corners, and processing headers (`NUNSPLIT`, `UMBMETH`, `AREAMETH`, `AREACOMP`, `AREARAD`; magnetogram FITS also include `MAGSTAT="experimental"`). Extensions are stored in order: `UMBRA`, `WHOLE_SPOT`, `PENUMBRA_ONLY` (zero for background; unsplit spots appear only in `WHOLE_SPOT`), `LAT`, and `LON` (Stonyhurst degrees). Prefer `group.label_mask("whole_spot")` or `group.penumbra_only_mask` over legacy `penumbra` / `penumbra_mask` attributes.
- **HARP membership in the manifest:** `model.harp_member_codes` records accepted HMI bitmap codes, and `observations[].alignment.harps[]` records `member_pixels` on the aligned grid. A `no_members` status means the patch had no member pixels at that time (its regional row still records zero detections; check this before interpreting zero as a quiet region).
- **Run manifest (`catalog_metadata.json`):** Matches [run.schema.json](../ssc/run.schema.json) and records settings, `run_id`, `source_sha256`, `field_definitions`, `method.measurement_status`, checkpoint digest, query strings, FITS inventory, execution environment, flags, alignment offsets, staged timings (in seconds; `segmentation` already includes `prepare_and_align` and `inference`), output SHA-256 hashes, and per-slot coverage. The `detections` summary counts committed continuum rows per exposure and HARP.

## Export formats and directory layout

- **`csv`**: writes `catalog.csv` (feature rows), `regions.csv` and `regions_enriched.csv` (when `include_regions=True`), and `magnetic_structure.csv`, `potential_field.csv`, `decay_index.csv` (when `extrapolation` is enabled). Distribute `catalog_metadata.json` alongside CSV files to retain field definitions and provenance.
- **`sqlite`**: writes `catalog.sqlite` containing `spots`, `coverage`, `metadata`, a continuum-only `features` view, `regions` and `regions_enriched` (when `include_regions=True`), and the three model tables (when `extrapolation` is enabled). *(Non-streaming `Catalog.save()` writes `spots`, `regions`, and `regions_enriched`.)*
- **`parquet`**: writes compressed `catalog.parquet`, `regions.parquet`, `regions_enriched.parquet`, and optional model Parquet tables with UTC timestamps (requires `pyarrow`: `pip install "sheffield-solar-catalog[parquet]"`).
- **`fits`**: writes per-region prepared continuum and magnetogram FITS cutouts with `UMBRA`, `WHOLE_SPOT`, `PENUMBRA_ONLY`, `LAT`, and `LON` extensions.
- **`png` / `pdf`**: renders annotated region cutouts with whole-spot and umbral contours (plus full-disc overviews when `full_disk=True`).
- **`html`**: creates a self-contained `report.html` summary with coverage, plots, and bounded preview tables (up to 500 regional records, 200 measurement rows, 100 flagged/missing slots, and 20 illustrated regions).

A streamed run directory (such as `research-july/`) contains both public exports and internal state:

```text
research-july/
├── catalog.csv / catalog.parquet                   # Feature table (according to selected formats)
├── regions.csv / regions.parquet                   # Compact regional summary table (when include_regions=True)
├── regions_enriched.csv / regions_enriched.parquet # 28-column enriched group table (when include_regions=True)
├── catalog.sqlite                                  # Queryable SQLite export (when sqlite selected)
├── report.html                                     # Standalone HTML summary (when html selected)
├── magnetic_structure.csv / .parquet               # Optional model tables (when extrapolation enabled)
├── potential_field.csv / .parquet
├── decay_index.csv / .parquet
├── catalog_metadata.json         # Full manifest: definitions, coverage, SHA-256 digests
├── run_config.json               # Portable recipe for ssc.load_config() / ssc replay
├── METHODS.md                    # Auto-generated plain-text methods summary
├── CITATION.bib                  # BibTeX entries for SSC and segmentation methods
├── products/                     # Immutable per-attempt image/FITS outputs
└── .ssc/
    └── index.sqlite              # Internal streaming index used by ssc.open_catalog() and resume
```

Keep the hidden `.ssc/` directory and raw FITS inputs (`data_dir`) with the run if you plan to reopen, resume, re-export, plot cutouts, or verify the catalogue later.

*(Note: `ssc.run()` does not write `coverage.parquet` automatically. Coverage is stored inside `catalog.coverage()`, `catalog_metadata.json`, and the SQLite `coverage` table; published catalogue releases export it explicitly as `coverage.parquet`.)*
