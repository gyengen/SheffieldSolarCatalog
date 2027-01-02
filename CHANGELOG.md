# Changes

## 0.4.7 · 2 January 2027

- **Per-table Parquet row groups and committed inventory preservation (science-compatible checkpoint resume from `0.4.1` to `0.4.6`):**
  - **Per-table Parquet row-group defaults (`explorer/scripts/merge_chunks.py`, `explorer/scripts/enrich_regions.py`):** Split the single shared `row_group_size = 75_000` default into `regions_row_group_size = 10_000` (for `regions.parquet` and `regions_enriched.parquet`), `spots_row_group_size = 50_000` (for `ssc_spots_*.parquet`), and `coverage_row_group_size = 75_000` (for `coverage.parquet`), with matching CLI flags (`--regions-row-group-size`, `--spots-row-group-size`, `--coverage-row-group-size`) and keeping `--row-group-size` as an optional override for all tables. Lowered the standalone `enrich_regions.py` default from `50_000` to `10_000`. Existing per-chunk writes via `ssc/parquet.py` already use `4,096`-row batches, so running `0.4.6` HPC jobs do not need to restart. `catalog-v0.2` remains immutable on Zenodo (`0.4.1` to `0.4.6`); future releases benefit automatically.
  - **Preserve committed inventory snapshots in `register()` (`ssc/records.py`):** Skip overwriting `inventory` rows already referenced by committed `observations.inputs` inside `register()`, preventing overlapping mid-run JSOC re-exports from silently replacing provenance records (including new keys such as `NOAA_ARS` / `NOAA_NUM` on `0.4.5+`). Startup refresh in `records()` still detects replaced or removed local files so resume re-processes genuine input changes.
  - **Compatible patch resume (`ssc/progress.py`):** Add `"0.4.6"` to `_COMPATIBLE_RESUME_VERSIONS` so verified checkpoints started on `0.4.1` to `0.4.6` resume cleanly on `0.4.7` while recording exact `resumed_from` provenance on `segments.environment`.
  - **Verification tests:** Add `test_merge_chunks_per_table_row_groups` in `explorer/tests/test_release_tooling.py`; add `test_committed_inventory_not_overwritten_on_resume` and extend `test_compatible_patch_resume_records_provenance` in `tests/reliability/test_streaming_and_recovery.py` (registered in `ssc/verification/metadata.json`).

## 0.4.6 · 31 December 2026

- **JSOC empty-JSON polling fail-fast (science-compatible checkpoint resume from `0.4.1` to `0.4.5`):**
  - **Consecutive empty-JSON poll cap (`ssc/fetch.py`):** In `_wait_for_export()`, fail fast with `TimeoutError` after `MAX_EMPTY_JSON_POLLS = 6` consecutive empty/non-JSON `DrmsExportError` (`status=4`) poll responses (roughly 90 s at 15 s cadence) instead of looping until the full batch export deadline (40 min by default). Non-empty-JSON retryable transient errors (`URLError`, `TimeoutError`, `ConnectionResetError`, HTTP 429/5xx) reset the streak so ordinary network blips still retry normally. `_download_files()` remains single-attempt so SSC does not multiply JSOC requests or prolong external locks.
  - **Compatible patch resume (`ssc/progress.py`):** Add `"0.4.5"` to `_COMPATIBLE_RESUME_VERSIONS` so verified checkpoints started on `0.4.1` to `0.4.5` resume cleanly on `0.4.6` while recording exact `resumed_from` provenance on `segments.environment`.
  - **Verification tests:** Add `test_jsoc_poll_empty_json_cap_fails_fast` and extend `test_compatible_patch_resume_records_provenance` in `tests/reliability/test_streaming_and_recovery.py` (registered in `ssc/verification/metadata.json`).

## 0.4.5 · 30 December 2026

- **Core audit fixes (science-compatible checkpoint resume from `0.4.1` to `0.4.4`):**
  - **Quiet-Sun zero-HARP confirmation (`ssc/fetch.py`, `ssc/records.py`, `ssc/progress.py`, `ssc/observation.py`):** When a JSOC batch returns fewer distinct `hmi.Mharp_720s` timestamps than expected, SSC checks `hmi.M_720s` (`QUALITY == 0`) against `hmi.Mharp_720s` (`T_REC`), records verified zero-HARP slots in `harp/.quiet_slots.json` and the `quiet_harps` SQLite table, and classifies them as `no_numbered_harp` (using a `min(tolerance, 360 s)` window so adjacent corrupted frames cannot borrow confirmation) instead of `missing_harp`.
  - **`NOAA_AR` / `NOAA_ARS` resolution and DRMS sentinel clamping (`ssc/observation.py`, `ssc/records.py`, `ssc/index.py`, `ssc/pipeline.py`):** Add `HarpPatch.noaa_ars`, clamp non-positive DRMS sentinel values (such as `-2147483648`) to `0`, fall back to the first positive entry in `NOAA_ARS` when `NOAA_AR` is `0`/missing, store `NOAA_ARS`/`NOAA_NUM` in inventory metadata, and record `noaa_ars` in alignment provenance when a HARP spans multiple NOAA regions. Live JSOC inspection confirms `hmi.Mharp_720s` already populates `NOAA_AR` with the best-matching region when `NOAA_NUM > 1`, so multi-NOAA HARPs are not skipped under `0.4.4`.
  - **Timestamps and leap seconds (`ssc/observation.py`):** Handle trailing `Z`, `:60` UTC leap-second and TAI rounded-second rollover (still rejecting `:61`), and `leap_second_strict="silent"` in both `parse_jsoc_time()` and `_map_time()`.
  - **`aggregate_enriched()` strictness (`ssc/analysis.py`):** Validate magnetogram `unit` (`g`, `gauss`, `mx/cm2`, `mx/cm^2`, or omitted) for `mean_field_g` and require complete `n`-spot participation for area-weighted group means and centroid-spread bounds (propagating `None` when any spot contribution is missing).
  - **Potential-field geometry edge cases (`ssc/potential.py`, `ssc/atmosphere.py`):** Exclude far-side (`mu <= 0`) and off-hemisphere (`z <= 0`) pixels before storing `remap()` pixel coordinates so near-limb ROIs cannot fold over, and fill enclosed interior `NaN` holes with `scipy.ndimage.binary_fill_holes` before computing the outer-boundary context `margin` in `solve()`.
  - **Offline precedence, resume transport settings, and JSON Schema (`ssc/configuration.py`, `ssc/streaming.py`, `ssc/planning.py`, `ssc/progress.py`, `ssc/cli.py`, `ssc/run.schema.json`):** Stop `offline=True` from overwriting an explicit `local=False` (enforced in `Plan.summary()` and `run_streaming()` preflight); persist and restore `export_method`, `batch_size`, `poll_seconds`, and `max_wait_polls` in `cli.resume()` (with optional `--export-method` and `--batch-size` flags) and exclude those transport keys from `resume_diff()`; allow `0.4.4` checkpoints to resume on `0.4.5`; allow selective-series retry objects in `run.schema.json` `queries`.
  - **Reference registry integrity (`ssc/models.json`):** Restore the verified 64-character SHA-256 digest for `Umbra_and_Penumbra/k_all.py`.
  - **Verification tests:** Added `test_harp_noaa_ars_fallback_and_sentinel`, `test_near_limb_remap_no_farside_foldover_and_hole_margin`, and `test_quiet_sun_zero_harps_and_resume_transport`, and extended existing tests in `tests/` (registered in `ssc/verification/metadata.json`).

## 0.4.4 · 30 December 2026

- **Backward-compatible checkpoint resume across `0.4.1`, `0.4.2`, and `0.4.3`:**
  - Allow `Progress.initialize()` (`resume=True`) to resume existing `.ssc/index.sqlite` checkpoints started under `0.4.1`, `0.4.2`, or `0.4.3` when **every** scientific and input setting matches identically (`start_utc`, `end_utc`, `cadence`, `data_dir`, `device`, `formats`, `columns`, `include_regions`, `full_disk`, `quality`, `source`, `extrapolation`, `harp_tolerance_minutes`).
  - Record exact per-segment transition provenance (`software_version`, `source_sha256`, and `resumed_from: {version, source_sha256}`) inside `segments.environment` so mixed-version runs remain transparently documented in `catalog_metadata.json`.
  - Keep strict rejection for any changed scientific/input setting, unknown versions, modified source trees on the same version, `resume=False`, and `ssc.load_config()` single-snapshot replay (`ssc/publication.py`).
  - Add `test_compatible_patch_resume_records_provenance` to `tests/reliability/test_streaming_and_recovery.py` (registered in `ssc/verification/metadata.json`).

## 0.4.3 · 29 December 2026

- **Built-in enriched active-region table (`regions_enriched`):**
  - Add the 28-column `regions_enriched` active-region table (`REGION_ENRICHED`, `aggregate_enriched()`, and `catalog.regions_enriched()`) alongside the unchanged 11-column `regions` table.
  - Uses disjoint `whole_spot` continuum rows for counts, areas, area-weighted centroids, circular mean Carrington longitude (`[0, 360)`), centroid-spread bounds, `mu_aw`, and `contrast_aw`; joins `whole_spot` magnetogram rows on `feature_id` for fluxes and `mean_field_g`; propagates unavailable contributions as `NULL`; and preserves quiet patches (`spots == 0`) with `NULL` geometry, ratios, and spread bounds.
  - Export `regions_enriched.parquet`, `regions_enriched.csv`, and SQLite table `regions_enriched` automatically whenever `include_regions=True` (no changes to the internal `.ssc/index.sqlite` schema; backward-compatible resume from `0.4.1`/`0.4.2` checkpoints was enabled in `0.4.4`).
  - Register field definitions in `ssc/dictionary.py` and document the table in `docs/DATA_DICTIONARY.md`, `docs/guide/analyse.md`, `docs/PARAMETERS.md`, `docs/catalogue/contents.md`, and `docs/start/offline.md`.
  - Add `test_regions_enriched` to `tests/measurements/test_measurements_and_exports.py` (registered in `ssc/verification/metadata.json`).

## 0.4.2 · 29 December 2026

- **JSOC acquisition reliability (no changes to scientific outputs, schemas, tolerances, or checkpoint format):**
  - On resume, single-slot retries now re-export only the series missing from that slot (e.g. only `hmi.Mharp_720s` when continuum and magnetogram are already matched), instead of all three. A missing continuum still requests every series. `fetch._download_files()` gains an optional `series=` subset; `batches.queries` provenance records only the series actually queried.
  - Retry transient JSOC status polls that return an empty/non-JSON body (`drms` `DrmsExportError: Expecting value … [status=4]`) and `ConnectionResetError` within the existing `poll_seconds * max_wait_polls` window. Other `DrmsExportError`s (e.g. a malformed query) still fail immediately.
  - Add mocked offline tests (`tests/reliability/test_streaming_and_recovery.py`, registered in `ssc/verification/metadata.json`).

## 0.4.1 · 27 December 2026

- **Opt-in packaged JSOC exports and configurable streaming batch size:**
  - Add `export_method` (`"url"` default, or `"url-tar"`) to `ssc.download()`, `ssc.plan()`, `ssc.run()`, and the `ssc plan` / `ssc run` CLI commands (`--export-method`). `"url-tar"` requests one temporary tar archive per series per batch, safely extracts regular `.fits` members into `obs/` and `harp/` (blocking path traversal, symlinks/special files, and duplicate filenames), ignores non-FITS metadata files, and removes the temporary archive immediately.
  - Add configurable `batch_size` (positive integer, default `24` slots) to `ssc.plan()`, `ssc.run()`, `ssc.records.windows()`, `ssc.records.records()`, and the `ssc plan` / `ssc run` CLI commands (`--batch-size`), updating `Plan.summary()["fresh_exports"]` accordingly.
  - Retry transient `URLError` / `TimeoutError` (and HTTP 429/5xx) errors while polling JSOC export status within the existing `poll_seconds * max_wait_polls` timeout window.
  - Neither option alters saved `ssc-plan-1` recipes, resume compatibility keys, scientific algorithms, or catalogue schemas (`Schema 2.5`).
  - Add mocked offline tests covering `url-tar` extraction/safety, empty tar exports, transient poll retries, `batch_size` windowing, and CLI flags (`tests/reliability/test_streaming_and_recovery.py`, registered in `ssc/verification/metadata.json`).

## 0.4.0 · 26 December 2026

- **First formal public release (`0.4.0`, Schema 2.5):**
  - Completes systematic verification across all 91 tracked scientific parameters and external identifiers (`40` literature sanity checks across 12 solar-physics case studies, `16` equivalent checks, `35` automated numerical verifications, `0` untested) and `174` automated verification cases (`VERIFICATION.md` refreshed from clean installed-wheel runs).
  - Reorders and polishes all 12 scientific case studies into a self-contained progression from solar-cycle and cross-catalogue checks through single-region evolution, sunspot morphology/geometry, and potential-field modelling (`docs/gallery/`).
  - Switches user-facing installation documentation (`README.md`, `docs/start/install.md`, `docs/performance.md`) to PyPI `pip install` and removes pre-release status labels across the repository and website.
  - Publishes via GitHub as the canonical release source feeding PyPI (OIDC Trusted Publishing), Zenodo archival DOI minting, and conda-forge.
  - No changes to scientific algorithms, measurement definitions, or catalogue schemas relative to `0.4.0rc1` (`Schema 2.5`).

## 0.4.0rc1 · 25 December 2026

- **Phase 2 pre-release readiness check (transition from `.devN` to PEP 440 release candidate `0.4.0rc1`):**
  - Move website and repository status metadata from under development to pre-release, removing the top under-development banner from the website.
  - Fix the stale BibTeX entry key in `CITATION.bib` (`@misc{ssc040rc1,`) to match `ssc.cite("bibtex")` and enforce key, version, and changelog consistency in CI and release workflows.
  - Fix `website/build.py` changelog date stripping to recognise PEP 440 pre-release (`aN`, `bN`, `rcN`) and post-release suffixes in addition to `.devN`.
  - Harden `.github/workflows/release.yml` as the GitHub-anchored release pipeline (validating PEP 440 canonical versions, changelog entry presence, lockfile and citation metadata, clean sdist/wheel packaging, bundled licence files, and full offline `ssc self-test --offline` on the built wheel before creating a GitHub Release and publishing via OIDC Trusted Publishing to TestPyPI for pre-releases or PyPI for stable releases).
  - Add a conda-forge v1 recipe template (`packaging/conda-forge/recipe.yaml`) and maintainer publishing guide (`packaging/RELEASING.md`) covering GitHub as the single source of truth feeding TestPyPI/PyPI, Zenodo DOI archiving, and conda-forge (`staged-recipes` and `regro-cf-autotick-bot`), excluding `packaging/` from the Python sdist.
  - No changes to scientific algorithms, measurement definitions, or catalogue schemas (`Schema 2.5`).

## 0.4.0.dev4 · 25 December 2026

- **Complete Phase 1 numerical verification across all 91 tracked scientific parameters (`40` literature sanity checks, `16` equivalent checks, `35` numerical verifications, `0` untested):**
  - Add `test_statistical_moments` and `test_magnetic_centroids_and_offset` to `tests/measurements/test_measurements_and_exports.py`, verifying `intensity_skewness`, `intensity_excess_kurtosis`, `field_skewness`, `field_excess_kurtosis`, `magnetic_x_px`, `magnetic_y_px`, and `centroid_offset_px` against analytical formulas, independent SciPy population moments (`bias=True`), affine/sign-flip symmetries, NaN handling, constant/zero-flux undefined edges, and end-to-end `measure_group()` outputs.
  - Add `test_nn_probability_diagnostics` to `tests/segmentation/test_mask_refinement_and_inference.py`, verifying `nn_mean_probability` and four-connected inner-boundary `nn_boundary_probability` on controlled probability maps without requiring PyTorch, model weights, or a GPU.
  - Add `test_diagnostics_controlled_vectors`, `test_potential_field_fourier_diagnostics`, and `test_potential_field_buried_bipole_and_footprints` to `tests/magnetic_modelling/test_potential_field.py`, isolating `ssc.potential.diagnostics()` and verifying all 10 remaining `potential_field` parameters (`mean_abs_bz`, `max_b`, `std_b`, `positive_flux_mx`, `negative_flux_mx`, `signed_flux_mx`, `unsigned_flux_mx`, `flux_imbalance`, `inclination_deg`, `polarity_separation_mm`) against controlled vector arrays, balanced and unbalanced analytical Fourier modes, an asymmetric buried-monopole bipole across heights `0–10 Mm` (capturing lateral flux escape on restricted footprints), and multi-target catalogue extrapolations.
- Register all 6 new checks in `ssc/verification/metadata.json` (`174` total cases across 7 verification objectives) so they run automatically under `ssc self-test --offline` and per-suite runs.
- Rename **4. Parameter validation** to **4. Parameter verification and scientific evidence** (`docs/verification/parameters.md`, preserving URL), clarify complementary scientific evidence levels, and update `docs/verification/index.md`, `VERIFICATION.md`, `TESTING.md`, `tests/README.md`, and suite READMEs. No changes to measurement algorithms, schemas, or historical case-study/benchmark records.

## 0.4.0.dev3 · 24 December 2026

- Reorganise eight case studies into ten, from solar-cycle comparisons to individual sunspot and magnetic modelling studies. Split the scaling and cross-catalogue studies into focused pages; add explicit evaluated-parameter lists, clarify the critical-height explanation and repair magnetic autocorrelation notation. Update navigation and parameter evidence links. Archived data, figures, original analysis versions and numerical evidence are retained; earlier changelog entries use their original numbering.

## 0.4.0.dev2 · 24 December 2026

- Add an optional `benchmark` dependency extra and packaged workloads using pytest-benchmark and psutil. Record timing distributions, existing SSC stage timings, hardware snapshots, process high-water RSS, generated storage, and portable input/model provenance. Reports are informational (HTML, JSON and CSV), independent of scientific verification.
- Add a documented CPU reference benchmark and reproduction/profiling instructions to the Performance page. No changes to scientific methods or catalogue schemas.

## 0.4.0.dev1 · 24 December 2026

- **Begin the 0.4 development milestone (systematic parameter validation):** Recognises the expansion of SSC’s independent literature sanity checks across Case Studies 1–7 (covering a majority of SSC’s scientific parameters and external identifiers: `52 / 91` tracked parameters, with `36` direct literature sanity checks and `16` verified equivalent checks across solar-cycle laws, sunspot scaling, magnetic field modelling, and cross-catalogue comparisons against Debrecen DPD/HMIDD, NOAA/SWPC, WDC-SILSO, and HMI SHARP), and establishes the 0.4 series as the milestone targeting comprehensive scientific parameter testing.
- **Incompatible schema change (Schema 2.5):** Remove the exploratory single-spot dyadic box-counting fractal dimension column and its helper from `ssc.metrics`, `ssc.dictionary`, and the `"morphology"` column preset (`69` catalogue feature columns, `"morphology"` preset `24` columns). Evaluation on both real HMI sunspots and synthetic shapes showed systematic discretisation bias ($D < 1.0$ on analytic circles and `44.2%` of populated spots, plus fixed-grid overshoots on squares) and insufficient scale range on individual HMI sunspots; use ensemble perimeter–area scaling (`perimeter_px` vs. `n_pixels`) and per-spot shape indices (`circularity`, `solidity`, `convexity`) instead.
- Increment `ssc.provenance.SCHEMA` and `ssc/run.schema.json` to `"2.5"`, and update documentation, examples, and the parameter validation tracker (`55` tracked scientific catalogue parameters + `36` optional model parameters = `91` total).

## 0.3.2.dev1 · 23 December 2026

- Fix quiet-Sun background inflation in photospheric active-region magnetic flux measurements by adding `active_positive_flux_mx`, `active_negative_flux_mx`, `active_signed_flux_mx`, and `active_unsigned_flux_mx` to `magnetic_structure` in `ssc.potential.structure`: integrates unsmoothed photospheric $B_z$ strictly inside SSC’s mesoscale active-flux mask ($|B_{\text{smooth}}| \ge 100\,\text{G}$ after $\sigma = 5\,\text{Mm}$ Gaussian smoothing), matching independent HMI vector-magnetogram SHARP `USFLUX` to within 3.4% (median `0.97×`, $r = 0.98$) while removing the ~42% median quiet-Sun floor present in unthresholded rectangular-ROI `potential_field.unsigned_flux_mx`.
- Keep `potential_field.unsigned_flux_mx` unchanged as the unthresholded fixed-column vertical flux across heights and clarify the distinction in `docs/POTENTIAL.md` and `docs/DATA_DICTIONARY.md`.
- Update `ssc.atmosphere.solve` to withhold all derived `structure()` metrics dynamically when boundary coverage falls below 99%, and register all four active-flux columns in `ssc.dictionary`.
- Add unit and quiet-Sun noise-invariance regression test `test_active_region_flux_excludes_quiet_sun` in `tests/magnetic_modelling/test_potential_field.py` (and `ssc/verification/metadata.json`).
- Add **Case Study 4: Magnetic flux, polarity separation, and critical height** (`docs/gallery/flux-scaling.md`) validating native `ssc 0.3.2.dev1` `active_*_flux_mx` outputs against HMI vector SHARP `USFLUX`, Wang & Sheeley (1989), Tian et al. (2003), and James et al. (2024), and update the parameter validation tracker (`docs/verification/parameters.md`).

## 0.3.1.dev1 · 22 December 2026

- Fix quiet-Sun contamination in photospheric polarity inversion line (`pil`, `pil_length_mm`, `h10_mm`, `h15_mm`, `h20_mm`) and active-region centroid (`polarity_separation_mm`, `tilt_deg`) diagnostics in `ssc.potential.structure`: restrict active PIL detection and photospheric polarity centroids to the mesoscale active magnetic region (`|B_smooth| >= 100 G` after $\sigma = 5\,\mathrm{Mm}$ Gaussian smoothing, using the convex hull of active opposite-polarity flux as the PIL domain). Quiet-Sun noise outside the active group no longer generates spurious zero-crossings that inflate `pil_length_mm` or bias `h15_mm` upward; unipolar or quiet-Sun patches now cleanly report `no_pil` and `NaN` separation. Full-ROI `flux_imbalance` and fine-scale ($\sigma = 1\,\mathrm{Mm}$, $|\nabla_h B_z| \ge 50\,\mathrm{G/Mm}$) strong-PIL metrics (`strong_pil_length_mm`, `near_strong_pil_flux_mx`) are preserved.
- Add unit and analytic buried-monopole regression tests for active-region PIL detection, quiet-Sun/unipolar rejection, and noise invariance in `tests/magnetic_modelling/test_potential_field.py`.
- Update Case Study 3 (`docs/gallery/modelling.md`), `docs/POTENTIAL.md`, and `docs/DATA_DICTIONARY.md` to use native SSC `0.3.1.dev1` `polarity_separation_mm`, `decay_index`, and `h15_mm` outputs directly against published critical-height relationships.
- Add **5. Parameter validation** (`docs/verification/parameters.md`) under Verification to track literature sanity checks and numerical verification across all 70 catalogue measurement columns and 36 optional potential-field parameters.

## 0.3.0.dev1 · 22 December 2026

- Begin the 0.3 development milestone, recognising accumulated improvements during the 0.2 development cycle: verified model acquisition, catalogue and magnetic measurement interfaces, segmentation and geometry corrections, research workflows, case studies, scientific documentation and AI integrity guidance. Preserve the earlier development history; this milestone introduces no additional measurement algorithm changes.
- Adopt a significance-based versioning policy using semantic release numbers and PEP 440 development suffixes. Record scientific and interface changes explicitly; use Git commits for routine development tracking.

## 0.2.0.dev34 · 22 December 2026

- Refine the AI and Scientific Integrity statement: distinguish agent-facing scientific guidance from instruction manipulation, acknowledge that its effectiveness remains untested, and recognise the continuing value of skilled scientific software development. No changes to scientific methods or runtime behaviour.

## 0.2.0.dev33 · 22 December 2026

- Present SSC’s five principles for AI and scientific integrity on the section overview with accessible icons. No changes to scientific methods or runtime behaviour.

## 0.2.0.dev32 · 22 December 2026

- Refine the AI and Scientific Integrity statement: prioritise critical evaluation over routine AI disclosure, encourage responsible agentic research and scientific disagreement, promote sustainable contributions and reproducibility independent of an AI conversation, and record appropriate evaluation evidence in pull requests. Preserve substantive scientific and external disclosure obligations. No changes to scientific methods or runtime behaviour.

## 0.2.0.dev31 · 22 December 2026

- Add the top-level AI and Scientific Integrity documentation section with an overview and five subpages, including FAIR research, guidance for AI agents and a proposed AI-resilience research programme. Add transparent root repository agent guidance and links from the README and contributing guide. No changes to scientific methods or runtime behaviour.

## 0.2.0.dev30 · 22 December 2026

- Document the scientific limitations of the LOS-based potential-field extrapolation, conservative observation-selection guidance, temporal projection effects and the distinction between potential and nonlinear force-free models. Link the guidance from scientific methods, verification limitations and the exploratory magnetic modelling case study. No change to numerical algorithms or automatic quality thresholds.

## 0.2.0.dev29 · 22 December 2026

- Consolidate scientific measurement examples into the research workflow, including continuum intensity and contrast, magnetic measurements, and umbra-to-spot membership. Retire the standalone Examples section and its generated companion notebook; retain the offline workflow and validation notebooks.
- Organise case studies into magnetic evolution, empirical sunspot-group growth, and an explicitly exploratory potential-field modelling study. Update navigation and cross-references.
- Document the expanded research workflow with real reference tables, segmentation inspection and video creation, descriptive statistics, filtering, plotting, temporal analysis and a basic random-forest training example. Website release history displays only version numbers and descriptions.

## 0.2.0.dev28 · 21 December 2026

- Replace `0.2.0.dev27`'s post-hoc dark-hole fill (`ssc.detect.fill_dark_holes` / `whole_spot_hole_fill`) with a coordinate-gated U-Net input umbral uplift (`soft_25_35` in `ssc.neural._normalise`, recorded in `model_info["input_umbra_floor"]`): finite on-disc continuum pixels below `0.35 I_qs` are monotonically lifted into `[0.25 I_qs, 0.35 I_qs]` strictly on the temporary U-Net input copy so deep umbrae never collide with zero-filled off-disc space, while off-disc zeros, penumbrae/quiet Sun (`>= 0.35 I_qs`), and raw continuum intensities used for K-means umbra separation and photometry remain untouched.
- Add a new **Known issues** website section (`docs/issues/dark-umbra-dropout.md`) documenting the root cause, Debrecen Cycle 24 & Cycle 25 real-HMI audit, masking-only before/after examples, design trade-offs, and standalone `unet_model.pth` warning.

## 0.2.0.dev27 · 21 December 2026

- Fix missing-core holes inside large, very dark umbrae: add intensity-gated interior dark-hole repair (`ssc.detect.fill_dark_holes`, recorded as `whole_spot_hole_fill="interior_dark_v1"` with per-HARP `filled_dark_hole_pixels` counts in run metadata) in `ssc/pipeline.py` so U-Net dropouts inside dark umbral cores are recovered over finite HARP pixels before K-means umbra separation, while enclosed bright quiet-Sun pockets, NaN samples, and non-HARP pixels remain empty.
- Document the dark-hole repair step in `docs/MODEL_CARD.md` and add unit and pipeline regression tests in `tests/segmentation/test_umbra_separation.py`.

## 0.2.0.dev26 · 20 December 2026

- Populate named authors, affiliations, and ORCIDs across `CITATION.cff`, `CITATION.bib`, `pyproject.toml`, `ssc.cite()`, `docs/about/index.md`, and `.zenodo.json` (matching the authors of Chen et al. 2025 and Wang et al. 2026).
- Add community and governance files (`CODE_OF_CONDUCT.md` and `.github/` issue and pull-request templates) ahead of public beta release and Zenodo/JOSS archiving.

## 0.2.0.dev25 · 20 December 2026

- Fix Carrington longitude (`lon_deg`) observer-parallax offset in `ssc/measure.py`: subtract the observer's Stonyhurst longitude (`HGLN_OBS`) before adding `CRLN_OBS` (`(lcm_deg - HGLN_OBS + CRLN_OBS) mod 360°`, with fallback to `image.carrington_longitude`), eliminating the ~0.013°–0.015° SDO geosynchronous parallax offset and matching SunPy's `HeliographicCarrington` frame to machine precision.
- Harmonise physical solar radius scaling on the IAU 2015 nominal solar radius (`SOLAR_RADIUS_KM = 695,700 km`) across `ssc/measure.py`, `ssc/potential.py` (orthographic Mm grid), and `ssc/atmosphere.py` (`0.1 R_sun = 69.57 Mm` curvature threshold), while keeping FITS `RSUN_REF` strictly for WCS sky projection.
- Update documentation (`docs/science/measurements.md`, `docs/KNOWN_ISSUES.md`, `docs/POTENTIAL.md`, `docs/gallery/geometry.md`) and add regression checks for nonzero `HGLN_OBS`, real 1 July 2023 HMI Carrington parity, and IAU 2015 potential-field scaling.

## 0.2.0.dev24 · 20 December 2026

- Clean up repository and source-distribution packaging: remove tracked `.DS_Store` and obsolete `dev8` `examples/reference/` outputs, and prune `MANIFEST.in` to omit `uv.lock`, historical `test-results/`, and CI files from source tarballs.
- Improve package metadata in `pyproject.toml` (`scipy>=1.10`, `scikit-image>=0.20`, Python 3.10–3.13 and Beta classifiers, and `Changelog` URL), convert `README.md` links to absolute URLs for PyPI, and update missing-extra install messages in `ssc/neural.py` and `ssc/io.py` to reference `sheffield-solar-catalog[nn]` and `sheffield-solar-catalog[parquet]`.
- Add `ssc --version` / `-V` to the command-line interface and verify version metadata alignment with installed distribution metadata.
- Regenerate `uv.lock` and `environments/linux-py312-{cpu,cu130}.txt` so locked installs include `platformdirs` and match the current package metadata.

## 0.2.0.dev23 · 20 December 2026

- Fix CUDA potential-field extrapolation (`PotentialField(device="auto")` and indexed `"cuda:N"` devices): `PotentialField`, `layers()`, `solve()`, and `planning.validate()` now validate and route indexed CUDA device strings (`"cuda:N"`) cleanly instead of failing when `hardware("auto")` resolves to `"cuda:0"`.
- Fix `ssc resume` / `ssc.cli.resume()` interaction with saved user preferences: pass `resume=True` explicitly so resuming does not silently create a new `run-<uuid>` folder when `ssc.configure(resume=False)` is saved, and raise an actionable `RuntimeError` when resuming a saved JSOC run while `ssc.configure(offline=True)` is active.
- Fix `Analysis.spots()` and `Analysis.umbrae()` magnetic column views so `columns=ssc.output_columns("magnetic")` and custom magnetic column lists overlay magnetogram `quantity`, `unit`, and channel statistics (`sum`, `mean`, `min`, `max`, `std`) consistently with `columns="magnetic"`, while continuum and mixed intensity views keep continuum statistics.
- Add regression tests for all three fixes (verification suite updated to 165 cases).

## 0.2.0.dev22 · 20 December 2026

- Remove the unused optional AGPL-3.0 YOLOv5x coverage check (`ssc/yolo_check.py`, `ssc/_yolo.py`, `ssc/_yolo_weights.py`) and `yolo_model.pt` release asset so `sheffield-solar-catalog` distributes cleanly under `BSD-2-Clause AND BSD-3-Clause` (declared via PEP 639 `license` in `pyproject.toml` and `CITATION.cff`).
- Fix Python API documentation rendering: expose inherited `Analysis` methods and public properties on `Catalog`, `CatalogIndex`, `SunspotGroup`, `Observation`, `HarpPatch`, and `PlotStyle`; clean up class docstrings; hide private `Observation._prepared` from `__init__`; and update `CITATION.cff` / `CITATION.bib`.
- Fix documentation accuracy against the codebase across `PARAMETERS.md`, `CONFIGURATION.md`, `DATA_DICTIONARY.md`, `workflow.md`, `REPRODUCIBILITY.md`, `POTENTIAL.md`, `MODEL_CARD.md`, `MODEL_RELEASE.md`, `TESTING.md`, `VERIFICATION.md`, and `performance.md`.
- Enable MathJax rendering for LaTeX equations across Scientific methods, upgrade `examples/01_catalogue.ipynb` and `examples/02_validation.ipynb` (clean HTML tables, no `assert` statements), and polish onboarding, Research workflow, and Case studies for consistent flow and navigation.

## 0.2.0.dev21 · 20 December 2026

- Restructure documentation across Getting started, Research workflow, Case studies, Scientific methods, Python API, Reference, and Verification with consistent Overview pages and numbered subpages.
- Embed verification figures in the offline and online Getting started examples and unify Conda setup instructions.

## 0.2.0.dev20 · 19 December 2026

- Add `ssc.download_model()` and `ssc download-model` to download and SHA-256-verify the U-Net weights from Python or the command line.
- Reorganise Getting started around a Conda workflow (`1. Install SSC and model`, `2. Verify installation`, `3. Offline example`, `4. Online example`).

## 0.2.0.dev19 · 18 December 2026

- Adopt BSD-2-Clause for the SSC core, confirm BSD-2-Clause permissions for the U-Net implementation and weights, record YOLOv5x checkpoint redistribution under AGPL-3.0, and retain the MorphSnakes notice.
- Link the [licensing guide](docs/about/licensing.md) from the distribution and website. Scientific algorithms and checkpoint digests are unchanged.

## 0.2.0.dev18 · 18 December 2026

- Fit two intensity clusters within each whole spot and retain candidate umbrae at a relative contrast of at least 15%. This replaces the 8-bit peak screen for umbrae. The U-Net and component filters are unchanged.
- Record the criterion in run metadata and generated methods. Historical runs keep their original description. Use the original software version to reproduce older partitions.
- Refresh the HMI gallery, contours and notebook. Recompute umbrae, penumbra-only areas and associated magnetic measurements together before comparing across versions.

## 0.2.0.dev17 · 18 December 2026

- Align the homepage with the documentation and outline the planned fixed-observation performance comparison.
- Remove the old benchmark scripts, timing reports, `ssc.benchmark()`, `ssc benchmark` and the CLI option `ssc plan --benchmark`. Use `--seconds-per-slot` with your own measured rate. Python plans still accept previously saved timing reports.
- Move the frozen HMI area references to the verification data directory. Scientific processing and acceptance criteria are unchanged.
- The Dev15 and Dev16 documentation updates introduced the project website, API reference and eight real-observation tutorials. Those updates used the dev14 scientific package.

## 0.2.0.dev14 · 18 December 2026

- Keep all 164 case identifiers in seven suites and 14 modules. Preserve scientific processing and numerical tolerances.
- Apply the same FITS comparison to standalone geometry, direct pytest and the complete run. Reserve exact replay for the original bytes.
- Verify locally available U-Net weights with a small forward pass when PyTorch is installed. Record the verified hosting status for both release assets.
- Show per-case acceptance criteria and measurements in the [verification report](VERIFICATION.md). Export measurements as JUnit properties.

## 0.2.0.dev13 · 17 December 2026

- Open staged products with write access for Windows file synchronisation. Report the failing test at its definition.
- Group 164 cases into seven objectives and 14 modules. Retain all 155 previous cases and their scientific thresholds.
- Check configured hardware, directories and local weights. Report progress, measurements, capability limits and interrupted cases.
- Compare decoded HMI inputs independently of exact archive replay. Cache verified reference exports and support `--refresh`.
- See [installed-wheel verification](VERIFICATION.md) and [FITS comparison](https://github.com/gyengen/SheffieldSolarCatalog/blob/ec0307afe2e93eb0370914c344f6f221621c9867/test-results/archive/dev13/verification.md). Scientific processing is unchanged.

## 0.2.0.dev12 · 17 December 2026

- Save, inspect and reset [user preferences](docs/CONFIGURATION.md) through `ssc.configure()`.
- Run `ssc.self_test()` or `ssc self-test` from the installed wheel. JSOC acquisition runs first unless offline or local input mode is selected. Independent checks continue after failed prerequisites.
- Add six acquisition and ten reliability cases. Retain the previous 139 cases and their numerical criteria. Report selected measured values, input hashes, skip reasons and blocked dependencies.
- Include pytest, jsonschema and platformdirs in the base installation. PyTorch, CUDA and PyArrow remain optional.
- Scientific algorithms and default segmentation parameters are unchanged. Use the original release for exact replay of earlier runs.

## 0.2.0.dev11 · 17 December 2026

- Organise 139 cases into [five verification suites](tests/README.md) with independent execution instructions, reference inputs and acceptance criteria.
- Include [installed-wheel results](https://github.com/gyengen/SheffieldSolarCatalog/blob/ec0307afe2e93eb0370914c344f6f221621c9867/test-results/archive/dev11/verification.md), per-case outcomes and input hashes in the source distribution.
- Scientific algorithms, model weights, measurement definitions and test tolerances are unchanged. Use dev10 for exact replay of dev10 runs.

## 0.2.0.dev10 · 15 December 2026

- Restrict catalogue masks and the optional YOLO coverage check to HMI bitmap codes 33 and 34. Code 2 denotes strong field outside the patch. The previous filter could duplicate detections, area and unsigned flux across neighbouring regions.
- Record the membership codes and aligned member counts. Retain the independent overlap warning. On the [1 July 2023 reference observation](docs/ALIGNMENT.md#membership-check), the change removes three duplicate detections and preserves all 18,971 distinct spot pixels.
- Use a fresh output directory to recompute earlier results. Local spot IDs and regional totals can change. The area formula, field conversion and model weights are unchanged. Use the original SSC version for exact replay.

## 0.2.0.dev9 · 15 December 2026

- Pin the supplied U-Net by SHA-256 in the packaged model registry. Include registry bytes in the source digest used for replay. See [installation and hosting](docs/MODEL_RELEASE.md).
- Add a separate, opt-in YOLOv5x diagnostic for groups missing from aligned HARP bitmaps. Preserve detection boxes and provisional identifiers on error. Standard catalogue processing, masks and scientific settings are unchanged.
- Use dev8 for exact replay of dev8 records. Earlier examples and their recorded test reports retain their original version.

## 0.2.0.dev8

- Replaced production MorphACWE with a fixed, per-spot two-peak screen and deterministic intensity K-means. The previous method is retained for explicit offline comparison.
- Schema 2.4 preserves unsplit parent IDs and suppresses unsupported subregion measurements. Review new and legacy counts separately.
- Recorded field definitions, verification scope and experimental magnetic status. Added a versioned citation, portable recipe, methods draft, plan estimates, progress display, local diagnostics and two offline tutorials.
- Added numerical and archive regression tests. Trained prediction validation and release permissions remain open.

## 0.2.0.dev7

- Added opt-in magnetic structure, potential-field profiles, energy and decay diagnostics. Schema 2.3 separates these outputs from ordinary spot measurements.
- Added eleven photospheric descriptors. The default CSV remains at 13 fields.
- Added post-processing, local field plots, optional layer archives and HTML profile previews. See [magnetic analysis](docs/POTENTIAL.md).

## 0.2.0.dev6

- Added flux, morphology, contrast, quality flags and HARP summaries. Schema 2.2 records the new methods.
- Public tables default to 13 columns plus a SQLite primary key. Use the all preset for complete tables. The streamed index keeps every measurement.
- Added catalogue views, evolution plots, Parquet export and a self-contained HTML report. See [column presets and export formats](docs/DATA_DICTIONARY.md#column-presets).

## 0.2.0.dev5

- Included a [testing guide](TESTING.md), 84 runnable test cases, derived HMI geometry, an input inventory and per-case results. The test supplement leaves the scientific code unchanged.
- Corrected the primary area estimates for whole spots, umbrae and penumbra-only masks in both image types. The calculation uses the full spherical Jacobian with cosine latitude and the two cross derivatives.
- Evaluated centred derivatives with neighbouring coordinates from the parent image. Added local longitude wrapping and propagated missing geometry.
- Retained the independent `spherical_area_*` corner calculation. Schema 2.1 records the method in exported rows and the area conventions in metadata. Archived dev4 results retain their original values.
- Added analytical and rotated-grid tests, repeated the HMI comparison on five test patches and checked all ten numbered HARP footprints.

## 0.2.0.dev4

- **Retrospective context for the 0.2 development series:** SSC moved away from the centrally hosted catalogue and interactive web application towards a distributable research library. The primary product became the scientific source code and reproducible workflow, enabling researchers to generate, inspect and verify their own catalogues locally from original observations. The website became a documentation resource rather than an interactive data centre.
- Added validated plans, a command line, a synthetic offline example, local streaming, status summaries and explicit missing-slot records.
- Made fresh runs non-destructive and added per-attempt product directories, recoverable snapshots, integrity verification, raw-file relinking and a cleanup preview.
- Preserved invalid pixels through rotation and added quality flags, valid counts, physical units and HARP-aware feature keys with fractional timestamps.
- Introduced schema 2.0 and an independent spherical area comparison. Table feature `penumbra` is now `whole_spot`. Use `penumbra_only` for the remaining pixels after removing umbrae. Revisit downstream queries and FITS readers.
- Added device-side FP32 blending, a low-memory fallback, bounded model caching, label slices, batched centroid transforms and regional field conversion in streaming runs without full-disc figures.
- Added execution records, machine-readable schemas, tests, benchmark scripts and release documentation.
- Preserve earlier catalogues in their original directories. Schema 2.0 uses a fresh streaming index; legacy `group.penumbra` remains the outer outline.

## 0.1.0

**Retrospective designation for the predecessor project.** This version number summarises the original Sheffield Solar Catalog on which the current SSC library was built; it does not represent a historically tagged software release.

- The original project focused on large-scale sunspot data production, maintaining a central catalogue and providing access through an interactive online website and data service.
- Sustaining central processing, data storage and the web application required substantial ongoing resources and maintenance effort. This placed competing demands on the time available for scientific validation, transparent measurement definitions and reproducibility.
- The experience informed the subsequent 0.2 development series: distribute the scientific software rather than primarily distributing pre-generated data, and enable researchers to produce and evaluate catalogues on demand using their own computing resources. The current website supports this approach through scientific documentation, verification evidence and reproducible research examples.

The original implementation is retained in the [legacy branch](https://github.com/gyengen/SheffieldSolarCatalog/tree/legacy) for historical reference.
