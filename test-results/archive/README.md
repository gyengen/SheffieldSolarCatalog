# Archived SSC verification runs

[Current results](../README.md) · [dev13 verification](dev13/overview.md) · [dev12 verification](dev12/overview.md) · [dev11 verification](dev11/overview.md) · [dev8 verification](dev8.md) · [dev8 installation checks](INSTALLED.md)

These reports retain the test names and case counts used for each version.

## Verification of Sheffield Solar Catalog 0.2.0.dev9

15 December 2026 · Linux · Python 3.12 · CPU with PyTorch, PyArrow and an HMI observation. [JUnit results](dev9-tests.xml) cover 137 tests against the extracted wheel. 135 passed. Two CUDA tests were skipped because a GPU was unavailable. The tests check the registry and rejection of incorrect downloads using a simulated server. The remote release address is untested.

## Verification of Sheffield Solar Catalog 0.2.0.dev8

14 December 2026 · Linux · Python 3.12 · 133 test cases

| Environment | Passed | Skipped | Failed |
|---|---:|---:|---:|
| Clean installation with development dependencies | 123 | 10 | 0 |
| Full-resolution HMI files, CPU PyTorch and PyArrow | 131 | 2 | 0 |

The clean installation omitted four raw HMI cases, four PyTorch cases and two Parquet cases. The full run skipped only the two CUDA checks because no GPU was available. Both reports record test timing and skip reasons. Machine names have been removed.

[HMI and CPU JUnit](hmi-cpu.xml) · [Offline JUnit](offline.xml) · [Test instructions](../../TESTING.md) · [Evidence and limits](dev8.md)

| Module | Case | Offline | HMI and CPU |
|---|---|---|---|
| test_alignment | `test_misregistration[other0]` | Passed | Passed |
| test_alignment | `test_misregistration[other1]` | Passed | Passed |
| test_alignment | `test_misregistration[other2]` | Passed | Passed |
| test_alignment | `test_fractional_shift` | Passed | Passed |
| test_alignment | `test_flip_inclusive_bounds_and_categories` | Passed | Passed |
| test_alignment | `test_quarter_turn` | Passed | Passed |
| test_alignment | `test_bad_origin[change0]` | Passed | Passed |
| test_alignment | `test_bad_origin[change1]` | Passed | Passed |
| test_alignment | `test_pipeline` | Passed | Passed |
| test_alignment | `test_real_hmi` | Skipped | Passed |
| test_alignment | `test_raw_slot_matches_offline_fixture_and_magnetic_reference` | Skipped | Passed |
| test_alignment | `test_real_hmi_potential` | Skipped | Passed |
| test_alignment | `test_peak_screen_on_real_intensities_with_proxy_outer_masks` | Skipped | Passed |
| test_area | `test_analytic_latitude_band[0.0]` | Passed | Passed |
| test_area | `test_analytic_latitude_band[35.21]` | Passed | Passed |
| test_area | `test_analytic_latitude_band[60.0]` | Passed | Passed |
| test_area | `test_analytic_latitude_band[-60.0]` | Passed | Passed |
| test_area | `test_rotated_and_mirrored_pixels_across_longitude_seam[-1-0]` | Passed | Passed |
| test_area | `test_rotated_and_mirrored_pixels_across_longitude_seam[-1-37]` | Passed | Passed |
| test_area | `test_rotated_and_mirrored_pixels_across_longitude_seam[-1-90]` | Passed | Passed |
| test_area | `test_rotated_and_mirrored_pixels_across_longitude_seam[-1-180]` | Passed | Passed |
| test_area | `test_rotated_and_mirrored_pixels_across_longitude_seam[1-0]` | Passed | Passed |
| test_area | `test_rotated_and_mirrored_pixels_across_longitude_seam[1-37]` | Passed | Passed |
| test_area | `test_rotated_and_mirrored_pixels_across_longitude_seam[1-90]` | Passed | Passed |
| test_area | `test_rotated_and_mirrored_pixels_across_longitude_seam[1-180]` | Passed | Passed |
| test_area | `test_shear_and_submap_boundaries` | Passed | Passed |
| test_area | `test_bad_geometry_stays_local_and_is_not_zero_area` | Passed | Passed |
| test_area | `test_area_method_in_archived_products` | Passed | Passed |
| test_area | `test_old_area_table_is_not_silently_mixed` | Passed | Passed |
| test_area | `test_old_bias_confined_to_diagnostic` | Passed | Passed |
| test_area | `test_remeasure_legacy_labels_without_overwriting_archive` | Passed | Passed |
| test_catalog | `test_disk_edge_hole_and_noise` | Passed | Passed |
| test_catalog | `test_parent_ids` | Passed | Passed |
| test_catalog | `test_refinement` | Passed | Passed |
| test_catalog | `test_missing_measurements` | Passed | Passed |
| test_catalog | `test_sqlite_migration` | Passed | Passed |
| test_catalog | `test_empty_catalog` | Passed | Passed |
| test_catalog | `test_time_scales` | Passed | Passed |
| test_catalog | `test_checkpoint` | Passed | Passed |
| test_catalog | `test_style_and_public_api` | Passed | Passed |
| test_hmi_geometry | `test_saved_geometry_and_inventory` | Passed | Passed |
| test_hmi_geometry | `test_published_area_comparison[B3.04_L-0.33]` | Passed | Passed |
| test_hmi_geometry | `test_published_area_comparison[B35.21_L-0.41]` | Passed | Passed |
| test_hmi_geometry | `test_published_area_comparison[B34.60_L39.76]` | Passed | Passed |
| test_hmi_geometry | `test_published_area_comparison[B70.42_L-1.03]` | Passed | Passed |
| test_hmi_geometry | `test_published_area_comparison[B1.33_L66.27]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9699]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9716]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9720]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9727]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9729]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9738]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9747]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9751]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9752]` | Passed | Passed |
| test_hmi_geometry | `test_each_numbered_footprint[HARP-9762]` | Passed | Passed |
| test_hmi_geometry | `test_shared_bitmap_pixels` | Passed | Passed |
| test_kmeans | `test_exact_two_means_matches_brute_force` | Passed | Passed |
| test_kmeans | `test_screen_inclusive_limits[89-10-0]` | Passed | Passed |
| test_kmeans | `test_screen_inclusive_limits[90-9-0]` | Passed | Passed |
| test_kmeans | `test_screen_inclusive_limits[90-10-10]` | Passed | Passed |
| test_kmeans | `test_screen_inclusive_limits[255-10-10]` | Passed | Passed |
| test_kmeans | `test_prominence_and_unimodal_rejection` | Passed | Passed |
| test_kmeans | `test_multiple_cores_different_parents_and_background` | Passed | Passed |
| test_kmeans | `test_rejected_components_do_not_gain_false_penumbrae` | Passed | Passed |
| test_kmeans | `test_against_generated_circle_and_previous_algorithm` | Passed | Passed |
| test_kmeans | `test_metrics_handle_missing_and_false_pixels` | Passed | Passed |
| test_kmeans | `test_reference_pixel_and_longitude_wrap` | Passed | Passed |
| test_outputs | `test_flux_and_weighted_centre` | Passed | Passed |
| test_outputs | `test_custom_snapshot_and_reexport` | Passed | Passed |
| test_outputs | `test_area_and_contrast` | Passed | Passed |
| test_outputs | `test_probability_and_shape` | Passed | Passed |
| test_outputs | `test_html_and_plot` | Passed | Passed |
| test_outputs | `test_quiet_overlap_and_filter` | Passed | Passed |
| test_outputs | `test_preset[basic]` | Passed | Passed |
| test_outputs | `test_preset[magnetic]` | Passed | Passed |
| test_outputs | `test_preset[morphology]` | Passed | Passed |
| test_outputs | `test_preset[quality]` | Passed | Passed |
| test_outputs | `test_preset[all]` | Passed | Passed |
| test_outputs | `test_parquet` | Skipped | Passed |
| test_potential | `test_harmonic_and_dc[shape0]` | Passed | Passed |
| test_potential | `test_harmonic_and_dc[shape1]` | Passed | Passed |
| test_potential | `test_harmonic_and_dc[shape2]` | Passed | Passed |
| test_potential | `test_boundary_divergence_and_curl` | Passed | Passed |
| test_potential | `test_pil` | Passed | Passed |
| test_potential | `test_reference_heights` | Passed | Passed |
| test_potential | `test_settings[kw0]` | Passed | Passed |
| test_potential | `test_settings[kw1]` | Passed | Passed |
| test_potential | `test_settings[kw2]` | Passed | Passed |
| test_potential | `test_settings[kw3]` | Passed | Passed |
| test_potential | `test_settings[kw4]` | Passed | Passed |
| test_potential | `test_model_roundtrip` | Passed | Passed |
| test_potential | `test_optional_and_custom` | Passed | Passed |
| test_potential | `test_parquet_model` | Skipped | Passed |
| test_potential | `test_gpu` | Skipped | Skipped |
| test_publication | `test_dictionary_covers_every_table` | Passed | Passed |
| test_publication | `test_read_only_plan_storage_time_and_cli` | Passed | Passed |
| test_publication | `test_benchmark_time_requires_matching_verified_workload` | Passed | Passed |
| test_publication | `test_portable_recipe_hides_paths_credentials_and_locks_code` | Passed | Passed |
| test_publication | `test_checkpoint_digest_cannot_be_silently_substituted` | Passed | Passed |
| test_publication | `test_products_are_citable_verifiable_and_experimental` | Passed | Passed |
| test_publication | `test_synthetic_replay_including_unsplit` | Passed | Passed |
| test_publication | `test_doctor_and_citation_cli_redaction` | Passed | Passed |
| test_publication | `test_methods_real_metadata_does_not_conflate_network_and_simulation` | Passed | Passed |
| test_science | `test_spherical_geometry_wrap_and_latitude` | Passed | Passed |
| test_science | `test_refinement_and_areas` | Passed | Passed |
| test_science | `test_fixed_point_matches_all_iterations` | Passed | Passed |
| test_science | `test_blend_against_reference[cpu]` | Skipped | Passed |
| test_science | `test_blend_against_reference[cuda]` | Skipped | Skipped |
| test_science | `test_checkpoint_download_mock` | Passed | Passed |
| test_science | `test_unet_cpu_forward_without_weights` | Skipped | Passed |
| test_streaming | `test_bad_options[opts0]` | Passed | Passed |
| test_streaming | `test_bad_options[opts1]` | Passed | Passed |
| test_streaming | `test_bad_options[opts2]` | Passed | Passed |
| test_streaming | `test_bad_options[opts3]` | Passed | Passed |
| test_streaming | `test_bad_options[opts4]` | Passed | Passed |
| test_streaming | `test_bad_options[opts5]` | Passed | Passed |
| test_streaming | `test_bad_options[opts6]` | Passed | Passed |
| test_streaming | `test_bad_options[opts7]` | Passed | Passed |
| test_streaming | `test_bad_options[opts8]` | Passed | Passed |
| test_streaming | `test_bad_options[opts9]` | Passed | Passed |
| test_streaming | `test_plan` | Passed | Passed |
| test_streaming | `test_full_example` | Passed | Passed |
| test_streaming | `test_distinct_statuses` | Passed | Passed |
| test_streaming | `test_empty_batch_and_strict` | Passed | Passed |
| test_streaming | `test_reject_and_preserve_zero` | Passed | Passed |
| test_streaming | `test_failed_retry_preserves_prior_and_recovers` | Passed | Passed |
| test_streaming | `test_interruption_after_move` | Passed | Passed |
| test_streaming | `test_export_failure_repaired` | Passed | Passed |
| test_streaming | `test_relink_and_corruption` | Passed | Passed |
| test_streaming | `test_partial_jsoc_retry_only_missing` | Passed | Passed |
| test_streaming | `test_label_corruption_detected_and_repaired` | Passed | Passed |
| test_streaming | `test_unsafe_replacement_blocked_before_acquisition` | Passed | Passed |
