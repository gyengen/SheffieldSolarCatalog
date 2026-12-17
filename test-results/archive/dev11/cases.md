# SSC dev11 case index

These outcomes come from the [recorded runs](verification.md). The names below select the same cases after the label update. For a single case, run `python -m pytest -v 'MODULE::CASE'` from the repository root using the module path and case name below.

[Suite overview](../../../tests/README.md) · [ID mapping and skip reasons](verification.json)

## [tests/geometry/test_hmi_reference_geometry.py](../../../tests/geometry/test_hmi_reference_geometry.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_each_numbered_footprint[HARP-9699]` | passed | passed |
| `test_each_numbered_footprint[HARP-9716]` | passed | passed |
| `test_each_numbered_footprint[HARP-9720]` | passed | passed |
| `test_each_numbered_footprint[HARP-9727]` | passed | passed |
| `test_each_numbered_footprint[HARP-9729]` | passed | passed |
| `test_each_numbered_footprint[HARP-9738]` | passed | passed |
| `test_each_numbered_footprint[HARP-9747]` | passed | passed |
| `test_each_numbered_footprint[HARP-9751]` | passed | passed |
| `test_each_numbered_footprint[HARP-9752]` | passed | passed |
| `test_each_numbered_footprint[HARP-9762]` | passed | passed |
| `test_published_area_comparison[B1.33_L66.27]` | passed | passed |
| `test_published_area_comparison[B3.04_L-0.33]` | passed | passed |
| `test_published_area_comparison[B34.60_L39.76]` | passed | passed |
| `test_published_area_comparison[B35.21_L-0.41]` | passed | passed |
| `test_published_area_comparison[B70.42_L-1.03]` | passed | passed |
| `test_saved_geometry_and_inventory` | passed | passed |
| `test_shared_bitmap_pixels` | passed | passed |

## [tests/geometry/test_image_registration_and_harp_membership.py](../../../tests/geometry/test_image_registration_and_harp_membership.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_bad_origin[inconsistent_CRVAL1]` | passed | passed |
| `test_bad_origin[missing_IMCRPIX2]` | passed | passed |
| `test_external_field_does_not_duplicate_a_neighbouring_spot` | passed | passed |
| `test_flip_inclusive_bounds_and_categories` | passed | passed |
| `test_fractional_shift` | passed | passed |
| `test_misregistration[translation_0.6px]` | passed | passed |
| `test_misregistration[rotation_0.2rad]` | passed | passed |
| `test_misregistration[pixel_scale_1.2]` | passed | passed |
| `test_peak_screen_on_real_intensities_with_proxy_outer_masks` | skipped | passed |
| `test_pipeline` | passed | passed |
| `test_quarter_turn` | passed | passed |
| `test_raw_slot_matches_offline_fixture_and_magnetic_reference` | skipped | skipped |
| `test_real_hmi` | skipped | passed |
| `test_real_hmi_potential` | skipped | passed |
| `test_yolo_coverage_uses_membership_after_rotation` | passed | passed |

## [tests/geometry/test_surface_area.py](../../../tests/geometry/test_surface_area.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_analytic_latitude_band[south_60deg]` | passed | passed |
| `test_analytic_latitude_band[equator]` | passed | passed |
| `test_analytic_latitude_band[north_35.21deg]` | passed | passed |
| `test_analytic_latitude_band[north_60deg]` | passed | passed |
| `test_area_method_in_archived_products` | passed | passed |
| `test_bad_geometry_stays_local_and_is_not_zero_area` | passed | passed |
| `test_old_area_table_is_not_silently_mixed` | passed | passed |
| `test_old_bias_confined_to_diagnostic` | passed | passed |
| `test_remeasure_legacy_labels_without_overwriting_archive` | passed | passed |
| `test_rotated_and_mirrored_pixels_across_longitude_seam[mirrored-rotation_0deg]` | passed | passed |
| `test_rotated_and_mirrored_pixels_across_longitude_seam[mirrored-rotation_180deg]` | passed | passed |
| `test_rotated_and_mirrored_pixels_across_longitude_seam[mirrored-rotation_37deg]` | passed | passed |
| `test_rotated_and_mirrored_pixels_across_longitude_seam[mirrored-rotation_90deg]` | passed | passed |
| `test_rotated_and_mirrored_pixels_across_longitude_seam[standard-rotation_0deg]` | passed | passed |
| `test_rotated_and_mirrored_pixels_across_longitude_seam[standard-rotation_180deg]` | passed | passed |
| `test_rotated_and_mirrored_pixels_across_longitude_seam[standard-rotation_37deg]` | passed | passed |
| `test_rotated_and_mirrored_pixels_across_longitude_seam[standard-rotation_90deg]` | passed | passed |
| `test_shear_and_submap_boundaries` | passed | passed |

## [tests/magnetic_modelling/test_potential_field.py](../../../tests/magnetic_modelling/test_potential_field.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_boundary_divergence_and_curl` | passed | passed |
| `test_gpu` | skipped | skipped |
| `test_harmonic_and_dc[grid_29x48]` | passed | passed |
| `test_harmonic_and_dc[grid_32x37]` | passed | passed |
| `test_harmonic_and_dc[grid_61x63]` | passed | passed |
| `test_model_roundtrip` | passed | passed |
| `test_optional_and_custom` | passed | passed |
| `test_parquet_model` | passed | passed |
| `test_pil` | passed | passed |
| `test_reference_heights` | passed | passed |
| `test_settings[descending_heights]` | passed | passed |
| `test_settings[nan_height]` | passed | passed |
| `test_settings[unsupported_free_energy_column]` | passed | passed |
| `test_settings[unknown_target]` | passed | passed |
| `test_settings[invalid_device]` | passed | passed |

## [tests/measurements/test_feature_catalogue.py](../../../tests/measurements/test_feature_catalogue.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_checkpoint` | passed | passed |
| `test_disk_edge_hole_and_noise` | passed | passed |
| `test_empty_catalog` | passed | passed |
| `test_missing_measurements` | passed | passed |
| `test_parent_ids` | passed | passed |
| `test_refinement` | passed | passed |
| `test_sqlite_migration` | passed | passed |
| `test_style_and_public_api` | passed | passed |
| `test_time_scales` | passed | passed |

## [tests/measurements/test_measurements_and_exports.py](../../../tests/measurements/test_measurements_and_exports.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_area_and_contrast` | passed | passed |
| `test_custom_snapshot_and_reexport` | passed | passed |
| `test_flux_and_weighted_centre` | passed | passed |
| `test_html_and_plot` | passed | passed |
| `test_parquet` | passed | passed |
| `test_preset[all]` | passed | passed |
| `test_preset[basic]` | passed | passed |
| `test_preset[magnetic]` | passed | passed |
| `test_preset[morphology]` | passed | passed |
| `test_preset[quality]` | passed | passed |
| `test_probability_and_shape` | passed | passed |
| `test_quiet_overlap_and_filter` | passed | passed |

## [tests/reliability/test_model_integrity_and_coverage.py](../../../tests/reliability/test_model_integrity_and_coverage.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_bitmap_and_numbering` | passed | passed |
| `test_default_pin` | passed | passed |
| `test_error_preserves_report` | passed | passed |
| `test_registry_download_target` | passed | passed |

## [tests/reliability/test_provenance_and_replay.py](../../../tests/reliability/test_provenance_and_replay.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_benchmark_time_requires_matching_verified_workload` | passed | passed |
| `test_checkpoint_digest_cannot_be_silently_substituted` | passed | passed |
| `test_dictionary_covers_every_table` | passed | passed |
| `test_doctor_and_citation_cli_redaction` | passed | passed |
| `test_methods_real_metadata_does_not_conflate_network_and_simulation` | passed | passed |
| `test_portable_recipe_hides_paths_credentials_and_locks_code` | passed | passed |
| `test_products_are_citable_verifiable_and_experimental` | passed | passed |
| `test_read_only_plan_storage_time_and_cli` | passed | passed |
| `test_synthetic_replay_including_unsplit` | passed | passed |

## [tests/reliability/test_streaming_and_recovery.py](../../../tests/reliability/test_streaming_and_recovery.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_bad_options[boolean_cadence]` | passed | passed |
| `test_bad_options[fractional_cadence]` | passed | passed |
| `test_bad_options[zero_cadence]` | passed | passed |
| `test_bad_options[nan_poll_interval]` | passed | passed |
| `test_bad_options[zero_wait_polls]` | passed | passed |
| `test_bad_options[negative_harp_tolerance]` | passed | passed |
| `test_bad_options[unsupported_jpeg]` | passed | passed |
| `test_bad_options[zero_png_dpi]` | passed | passed |
| `test_bad_options[invalid_device_gpu]` | passed | passed |
| `test_bad_options[string_resume_flag]` | passed | passed |
| `test_distinct_statuses` | passed | passed |
| `test_empty_batch_and_strict` | passed | passed |
| `test_export_failure_repaired` | passed | passed |
| `test_failed_retry_preserves_prior_and_recovers` | passed | passed |
| `test_full_example` | passed | passed |
| `test_interruption_after_move` | passed | passed |
| `test_label_corruption_detected_and_repaired` | passed | passed |
| `test_partial_jsoc_retry_only_missing` | passed | passed |
| `test_plan` | passed | passed |
| `test_reject_and_preserve_zero` | passed | passed |
| `test_relink_and_corruption` | passed | passed |
| `test_unsafe_replacement_blocked_before_acquisition` | passed | passed |

## [tests/segmentation/test_mask_refinement_and_inference.py](../../../tests/segmentation/test_mask_refinement_and_inference.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_blend_against_reference[cpu]` | passed | passed |
| `test_blend_against_reference[cuda]` | skipped | skipped |
| `test_checkpoint_download_mock` | passed | passed |
| `test_fixed_point_matches_all_iterations` | passed | passed |
| `test_refinement_and_areas` | passed | passed |
| `test_spherical_geometry_wrap_and_latitude` | passed | passed |
| `test_unet_cpu_forward_without_weights` | passed | passed |

## [tests/segmentation/test_umbra_separation.py](../../../tests/segmentation/test_umbra_separation.py)

| Case | Bundled data | With HMI |
|---|---|---|
| `test_against_generated_circle_and_previous_algorithm` | passed | passed |
| `test_exact_two_means_matches_brute_force` | passed | passed |
| `test_metrics_handle_missing_and_false_pixels` | passed | passed |
| `test_multiple_cores_different_parents_and_background` | passed | passed |
| `test_prominence_and_unimodal_rejection` | passed | passed |
| `test_reference_pixel_and_longitude_wrap` | passed | passed |
| `test_rejected_components_do_not_gain_false_penumbrae` | passed | passed |
| `test_screen_inclusive_limits[maximum_separation]` | passed | passed |
| `test_screen_inclusive_limits[separation_below_limit]` | passed | passed |
| `test_screen_inclusive_limits[both_at_limit]` | passed | passed |
| `test_screen_inclusive_limits[height_below_limit]` | passed | passed |
