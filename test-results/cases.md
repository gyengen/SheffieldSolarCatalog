# SSC 0.2.0.dev14 case index

[Verification report](../VERIFICATION.md) · [Machine-readable outcomes](verification.json) · [Earlier releases](https://github.com/gyengen/SheffieldSolarCatalog/tree/ec0307afe2e93eb0370914c344f6f221621c9867/test-results/archive/)

The two runs used the installed wheel on CPU. Select a module to inspect its assertions. The [testing guide](../TESTING.md) explains how to rerun cases.

## [tests/environment/test_environment.py](../tests/environment/test_environment.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Check CPU arithmetic against an exact sum | `test_cpu` | passed | passed |
| Check write access for configured directories | `test_directories` | passed | passed |
| Check PyTorch tensor operations | `test_torch` | passed | passed |
| Execute a tensor operation on the configured device | `test_requested_device` | passed | passed |
| Compare CPU and CUDA matrix products and measure free memory | `test_cuda_parity` | skipped | skipped |
| Verify local U-Net weights and exercise inference when PyTorch is installed | `test_checkpoint_digest` | skipped | passed |

## [tests/acquisition/test_data_acquisition.py](../tests/acquisition/test_data_acquisition.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Check the JSOC email format | `test_acquisition[email]` | skipped | skipped |
| Reach the JSOC metadata service | `test_acquisition[connectivity]` | skipped | skipped |
| Confirm JSOC recognises the address | `test_acquisition[registration]` | skipped | skipped |
| Locate all three HMI series at 12:00 TAI on 1 July 2023 | `test_acquisition[discovery]` | skipped | skipped |
| Export continuum, magnetogram and HARP FITS | `test_acquisition[download]` | skipped | skipped |
| Read one paired 4096 × 4096 observation and its HARP maps | `test_acquisition[integrity]` | skipped | passed |
| Compare decoded pixels and observing metadata with the original July slot | `test_acquisition[science]` | skipped | passed |

## [tests/geometry/test_hmi_reference_geometry.py](../tests/geometry/test_hmi_reference_geometry.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Verify the saved HMI geometry and inventory | `test_saved_geometry_and_inventory` | passed | passed |
| Compare the area of a 32 × 32 HMI rectangle with the archived value · B3.04 L-0.33 | `test_published_area_comparison[B3.04_L-0.33]` | passed | passed |
| Compare the area of a 32 × 32 HMI rectangle with the archived value · B35.21 L-0.41 | `test_published_area_comparison[B35.21_L-0.41]` | passed | passed |
| Compare the area of a 32 × 32 HMI rectangle with the archived value · B34.60 L39.76 | `test_published_area_comparison[B34.60_L39.76]` | passed | passed |
| Compare the area of a 32 × 32 HMI rectangle with the archived value · B70.42 L-1.03 | `test_published_area_comparison[B70.42_L-1.03]` | passed | passed |
| Compare the area of a 32 × 32 HMI rectangle with the archived value · B1.33 L66.27 | `test_published_area_comparison[B1.33_L66.27]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9699 | `test_each_numbered_footprint[HARP-9699]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9716 | `test_each_numbered_footprint[HARP-9716]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9720 | `test_each_numbered_footprint[HARP-9720]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9727 | `test_each_numbered_footprint[HARP-9727]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9729 | `test_each_numbered_footprint[HARP-9729]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9738 | `test_each_numbered_footprint[HARP-9738]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9747 | `test_each_numbered_footprint[HARP-9747]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9751 | `test_each_numbered_footprint[HARP-9751]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9752 | `test_each_numbered_footprint[HARP-9752]` | passed | passed |
| Reproduce the reference area for the numbered HARP · HARP-9762 | `test_each_numbered_footprint[HARP-9762]` | passed | passed |
| Identify pixels shared by HARP bitmaps | `test_shared_bitmap_pixels` | passed | passed |

## [tests/geometry/test_image_registration_and_harp_membership.py](../tests/geometry/test_image_registration_and_harp_membership.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Reject misaligned continuum and magnetic images · translation 0.6px | `test_misregistration[translation_0.6px]` | passed | passed |
| Reject misaligned continuum and magnetic images · rotation 0.2rad | `test_misregistration[rotation_0.2rad]` | passed | passed |
| Reject misaligned continuum and magnetic images · pixel scale 1.2 | `test_misregistration[pixel_scale_1.2]` | passed | passed |
| Measure a quarter-pixel shift | `test_fractional_shift` | passed | passed |
| Preserve mask categories and inclusive bounds after a flip | `test_flip_inclusive_bounds_and_categories` | passed | passed |
| Align an active region after a 90° rotation | `test_quarter_turn` | passed | passed |
| Reject an invalid HARP origin · inconsistent CRVAL1 | `test_bad_origin[inconsistent_CRVAL1]` | passed | passed |
| Reject an invalid HARP origin · missing IMCRPIX2 | `test_bad_origin[missing_IMCRPIX2]` | passed | passed |
| Check end-to-end image registration and membership | `test_pipeline` | passed | passed |
| Exclude a neighbouring spot outside the HARP | `test_external_field_does_not_duplicate_a_neighbouring_spot` | passed | passed |
| Use rotated HARP membership in the YOLO coverage check | `test_yolo_coverage_uses_membership_after_rotation` | passed | passed |
| Check full-disc registration within 0.5 pixel and five area comparisons | `test_real_hmi` | skipped | passed |
| Rebuild the archived masks and verify the magnetic reference | `test_raw_slot_matches_offline_fixture_and_magnetic_reference` | skipped | passed |
| Run the potential-field calculation on a central HARP | `test_real_hmi_potential` | skipped | passed |
| Screen real HMI intensities inside proxy spot masks | `test_peak_screen_on_real_intensities_with_proxy_outer_masks` | skipped | passed |

## [tests/geometry/test_surface_area.py](../tests/geometry/test_surface_area.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Recover the exact integral of a one-degree latitude band · equator | `test_analytic_latitude_band[equator]` | passed | passed |
| Recover the exact integral of a one-degree latitude band · north 35.21deg | `test_analytic_latitude_band[north_35.21deg]` | passed | passed |
| Recover the exact integral of a one-degree latitude band · north 60deg | `test_analytic_latitude_band[north_60deg]` | passed | passed |
| Recover the exact integral of a one-degree latitude band · south 60deg | `test_analytic_latitude_band[south_60deg]` | passed | passed |
| Preserve area across the longitude seam · mirrored-rotation 0deg | `test_rotated_and_mirrored_pixels_across_longitude_seam[mirrored-rotation_0deg]` | passed | passed |
| Preserve area across the longitude seam · mirrored-rotation 37deg | `test_rotated_and_mirrored_pixels_across_longitude_seam[mirrored-rotation_37deg]` | passed | passed |
| Preserve area across the longitude seam · mirrored-rotation 90deg | `test_rotated_and_mirrored_pixels_across_longitude_seam[mirrored-rotation_90deg]` | passed | passed |
| Preserve area across the longitude seam · mirrored-rotation 180deg | `test_rotated_and_mirrored_pixels_across_longitude_seam[mirrored-rotation_180deg]` | passed | passed |
| Preserve area across the longitude seam · standard-rotation 0deg | `test_rotated_and_mirrored_pixels_across_longitude_seam[standard-rotation_0deg]` | passed | passed |
| Preserve area across the longitude seam · standard-rotation 37deg | `test_rotated_and_mirrored_pixels_across_longitude_seam[standard-rotation_37deg]` | passed | passed |
| Preserve area across the longitude seam · standard-rotation 90deg | `test_rotated_and_mirrored_pixels_across_longitude_seam[standard-rotation_90deg]` | passed | passed |
| Preserve area across the longitude seam · standard-rotation 180deg | `test_rotated_and_mirrored_pixels_across_longitude_seam[standard-rotation_180deg]` | passed | passed |
| Handle a sheared grid and submap boundaries | `test_shear_and_submap_boundaries` | passed | passed |
| Keep invalid geometry local and distinguish it from zero area | `test_bad_geometry_stays_local_and_is_not_zero_area` | passed | passed |
| Retain the area method in archived products | `test_area_method_in_archived_products` | passed | passed |
| Prevent mixing area tables from different methods | `test_old_area_table_is_not_silently_mixed` | passed | passed |
| Keep the legacy area bias confined to diagnostics | `test_old_bias_confined_to_diagnostic` | passed | passed |
| Remeasure archived labels without overwriting them | `test_remeasure_legacy_labels_without_overwriting_archive` | passed | passed |

## [tests/segmentation/test_mask_refinement_and_inference.py](../tests/segmentation/test_mask_refinement_and_inference.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Handle latitude and longitude wrapping in spherical geometry | `test_spherical_geometry_wrap_and_latitude` | passed | passed |
| Check refined boundaries and enclosed areas | `test_refinement_and_areas` | passed | passed |
| Compare convergence with the full iteration count | `test_fixed_point_matches_all_iterations` | passed | passed |
| Compare blended prediction tiles with the numerical reference · cpu | `test_blend_against_reference[cpu]` | passed | passed |
| Compare blended prediction tiles with the numerical reference · cuda | `test_blend_against_reference[cuda]` | skipped | skipped |
| Verify a simulated checkpoint transfer | `test_checkpoint_download_mock` | passed | passed |
| Check U-Net output dimensions on CPU with initialised weights | `test_unet_cpu_forward_without_weights` | passed | passed |

## [tests/segmentation/test_umbra_separation.py](../tests/segmentation/test_umbra_separation.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Compare K-means with the minimum over every possible split | `test_exact_two_means_matches_brute_force` | passed | passed |
| Check whether the two intensity peaks permit an umbral split · separation below limit | `test_screen_inclusive_limits[separation_below_limit]` | passed | passed |
| Check whether the two intensity peaks permit an umbral split · height below limit | `test_screen_inclusive_limits[height_below_limit]` | passed | passed |
| Check whether the two intensity peaks permit an umbral split · both at limit | `test_screen_inclusive_limits[both_at_limit]` | passed | passed |
| Check whether the two intensity peaks permit an umbral split · maximum separation | `test_screen_inclusive_limits[maximum_separation]` | passed | passed |
| Reject weak secondary peaks and unimodal distributions | `test_prominence_and_unimodal_rejection` | passed | passed |
| Associate multiple cores with their own parent spots | `test_multiple_cores_different_parents_and_background` | passed | passed |
| Keep rejected components free of false penumbrae | `test_rejected_components_do_not_gain_false_penumbrae` | passed | passed |
| Compare a known circular core with the legacy method | `test_against_generated_circle_and_previous_algorithm` | passed | passed |
| Account for missed and spurious pixels | `test_metrics_handle_missing_and_false_pixels` | passed | passed |
| Check the reference pixel across Carrington zero | `test_reference_pixel_and_longitude_wrap` | passed | passed |

## [tests/measurements/test_feature_catalogue.py](../tests/measurements/test_feature_catalogue.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Distinguish a spot boundary from holes and noise | `test_disk_edge_hole_and_noise` | passed | passed |
| Associate each umbra with its parent spot | `test_parent_ids` | passed | passed |
| Refine the spot mask while preserving its structure | `test_refinement` | passed | passed |
| Represent missing measurements explicitly | `test_missing_measurements` | passed | passed |
| Read older SQLite catalogues | `test_sqlite_migration` | passed | passed |
| Save and reopen a catalogue with no detections | `test_empty_catalog` | passed | passed |
| Convert between observation time scales | `test_time_scales` | passed | passed |
| Detect missing or corrupted model weights | `test_checkpoint` | passed | passed |
| Validate plot settings and public functions | `test_style_and_public_api` | passed | passed |

## [tests/measurements/test_measurements_and_exports.py](../tests/measurements/test_measurements_and_exports.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Recover signed and unsigned magnetic flux and the weighted centre | `test_flux_and_weighted_centre` | passed | passed |
| Reopen selected fields and export the snapshot again | `test_custom_snapshot_and_reexport` | passed | passed |
| Check area and contrast measurements | `test_area_and_contrast` | passed | passed |
| Recover probability and shape measures | `test_probability_and_shape` | passed | passed |
| Generate the HTML view and plots | `test_html_and_plot` | passed | passed |
| Distinguish quiet and overlapping regions when filtering | `test_quiet_overlap_and_filter` | passed | passed |
| Verify exported columns for the selected preset · basic | `test_preset[basic]` | passed | passed |
| Verify exported columns for the selected preset · magnetic | `test_preset[magnetic]` | passed | passed |
| Verify exported columns for the selected preset · morphology | `test_preset[morphology]` | passed | passed |
| Verify exported columns for the selected preset · quality | `test_preset[quality]` | passed | passed |
| Verify exported columns for the selected preset · all | `test_preset[all]` | passed | passed |
| Reopen Parquet measurements | `test_parquet` | passed | passed |

## [tests/magnetic_modelling/test_potential_field.py](../tests/magnetic_modelling/test_potential_field.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Compare the uniform and sinusoidal field components at three heights · grid 29x48 | `test_harmonic_and_dc[grid_29x48]` | passed | passed |
| Compare the uniform and sinusoidal field components at three heights · grid 32x37 | `test_harmonic_and_dc[grid_32x37]` | passed | passed |
| Compare the uniform and sinusoidal field components at three heights · grid 61x63 | `test_harmonic_and_dc[grid_61x63]` | passed | passed |
| Recover the boundary and check field divergence and curl | `test_boundary_divergence_and_curl` | passed | passed |
| Locate the polarity inversion line | `test_pil` | passed | passed |
| Recover analytical decay indices and critical heights | `test_reference_heights` | passed | passed |
| Reject invalid potential-field settings · descending heights | `test_settings[descending_heights]` | passed | passed |
| Reject invalid potential-field settings · nan height | `test_settings[nan_height]` | passed | passed |
| Reject invalid potential-field settings · unsupported free energy column | `test_settings[unsupported_free_energy_column]` | passed | passed |
| Reject invalid potential-field settings · unknown target | `test_settings[unknown_target]` | passed | passed |
| Reject invalid potential-field settings · invalid device | `test_settings[invalid_device]` | passed | passed |
| Reopen the saved potential-field model | `test_model_roundtrip` | passed | passed |
| Check optional and custom model settings | `test_optional_and_custom` | passed | passed |
| Recover model measurements from Parquet | `test_parquet_model` | passed | passed |
| Compare CUDA and CPU potential fields | `test_gpu` | skipped | skipped |

## [tests/reliability/test_model_integrity_and_coverage.py](../tests/reliability/test_model_integrity_and_coverage.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Reject a checkpoint with the wrong SHA-256 digest | `test_default_pin` | passed | passed |
| Match detection boxes to numbered regions | `test_bitmap_and_numbering` | passed | passed |
| Preserve the coverage report when a check fails | `test_error_preserves_report` | passed | passed |
| Check the registered model download location | `test_registry_download_target` | passed | passed |

## [tests/reliability/test_provenance_and_replay.py](../tests/reliability/test_provenance_and_replay.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Document every catalogue field | `test_dictionary_covers_every_table` | passed | passed |
| Estimate storage and time without starting a run | `test_read_only_plan_storage_time_and_cli` | passed | passed |
| Use timing estimates only for a matching verified workload | `test_benchmark_time_requires_matching_verified_workload` | passed | passed |
| Omit private settings and pin the source in a portable recipe | `test_portable_recipe_hides_paths_credentials_and_locks_code` | passed | passed |
| Reject a substituted model digest | `test_checkpoint_digest_cannot_be_silently_substituted` | passed | passed |
| Check citations, product hashes and experimental labels | `test_products_are_citable_verifiable_and_experimental` | passed | passed |
| Replay generated observations including unsplit spots | `test_synthetic_replay_including_unsplit` | passed | passed |
| Keep private values out of diagnostics and citation output | `test_doctor_and_citation_cli_redaction` | passed | passed |
| Describe real observations separately from simulations | `test_methods_real_metadata_does_not_conflate_network_and_simulation` | passed | passed |

## [tests/reliability/test_streaming_and_recovery.py](../tests/reliability/test_streaming_and_recovery.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Reject invalid processing options before processing · boolean cadence | `test_bad_options[boolean_cadence]` | passed | passed |
| Reject invalid processing options before processing · fractional cadence | `test_bad_options[fractional_cadence]` | passed | passed |
| Reject invalid processing options before processing · zero cadence | `test_bad_options[zero_cadence]` | passed | passed |
| Reject invalid processing options before processing · nan poll interval | `test_bad_options[nan_poll_interval]` | passed | passed |
| Reject invalid processing options before processing · zero wait polls | `test_bad_options[zero_wait_polls]` | passed | passed |
| Reject invalid processing options before processing · negative harp tolerance | `test_bad_options[negative_harp_tolerance]` | passed | passed |
| Reject invalid processing options before processing · unsupported jpeg | `test_bad_options[unsupported_jpeg]` | passed | passed |
| Reject invalid processing options before processing · zero png dpi | `test_bad_options[zero_png_dpi]` | passed | passed |
| Reject invalid processing options before processing · invalid device gpu | `test_bad_options[invalid_device_gpu]` | passed | passed |
| Reject invalid processing options before processing · string resume flag | `test_bad_options[string_resume_flag]` | passed | passed |
| Check the processing plan before acquisition | `test_plan` | passed | passed |
| Verify the complete offline example and its exports | `test_full_example` | passed | passed |
| Distinguish missing observations from quiet regions | `test_distinct_statuses` | passed | passed |
| Handle an empty batch and strict processing | `test_empty_batch_and_strict` | passed | passed |
| Keep a valid zero distinct from a rejected measurement | `test_reject_and_preserve_zero` | passed | passed |
| Recover a failed retry without losing prior results | `test_failed_retry_preserves_prior_and_recovers` | passed | passed |
| Resume after an interruption during file replacement | `test_interruption_after_move` | passed | passed |
| Repair a failed export | `test_export_failure_repaired` | passed | passed |
| Relink input files and detect corruption | `test_relink_and_corruption` | passed | passed |
| Retry only missing JSOC slots | `test_partial_jsoc_retry_only_missing` | passed | passed |
| Detect and repair corrupted labels | `test_label_corruption_detected_and_repaired` | passed | passed |
| Reject unsafe replacement before acquisition | `test_unsafe_replacement_blocked_before_acquisition` | passed | passed |

## [tests/reliability/test_user_verification.py](../tests/reliability/test_user_verification.py)

| Objective | Case | Offline | Local HMI |
|---|---|---|---|
| Mask saved email and reset preferences without removing data | `test_private_preferences_and_reset` | passed | passed |
| Apply explicit, environment and saved settings in order | `test_explicit_environment_and_saved_precedence` | passed | passed |
| Preserve valid settings after a rejected update | `test_invalid_preferences_preserve_last_good_file` | passed | passed |
| Block model and observation downloads in offline mode | `test_offline_blocks_models_and_exports` | passed | passed |
| Block only dependent checks when email is missing | `test_missing_email_blocks_only_dependent_checks` | passed | passed |
| Keep addresses out of service errors | `test_service_exception_is_redacted` | passed | passed |
| Validate local input without contacting JSOC | `test_local_input_never_contacts_jsoc` | passed | passed |
| Compare HTML, JSON and JUnit results | `test_html_and_machine_results_agree` | passed | passed |
| Report interrupted workers as incomplete | `test_worker_failure_is_incomplete` | passed | passed |
| Prevent an entirely skipped run from passing | `test_all_skipped_cannot_pass` | passed | passed |
| Detect missing or modified cached files | `test_cache_integrity` | passed | passed |
| Distinguish a changed pixel or pointing from a changed comment | `test_science_fingerprint` | passed | passed |
