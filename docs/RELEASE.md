# Research release checklist

The package is a local research preview. No public release or repository tag is implied by the version.

| Object | Included | Still needed for publication |
|---|---|---|
| Software | Version, source distribution, wheel, CLI, citation file, tests, locked environments and CI definition | Confirm contributor names, licence and notices. Publish a matching tag and archive with a version DOI. Run CI and repeat on a second machine |
| Model | Architecture, model card, trusted HTTPS cache workflow, optional pinned hash, recorded actual hash | Approved weights, persistent URL, file size and checksum, redistribution terms, training/evaluation provenance |
| Catalogue | Versioned schema, units, local feature IDs, WCS, source identities, hashes, coverage and execution segments | Deposit a validated reference run and data dictionary with rights, funding, access details, identifiers and related software/model links |
| Scientific evidence | Offline fixture, real alignment, regional conversion and area comparisons, CPU tile parity | Evaluate whole spots and cores separately on labelled, independent observations. Include quiet cases, pores, crowded regions, seams, missing data, overlaps, orientations and limb distances |
| Performance | CPU instrumentation and synthetic test reports, bounded model cache and optional device merge | Confirm CUDA correctness and low-memory recovery with real weights. Record hardware, versions and repeat timings before making speed claims |

For the validation study, predeclare mask overlap, detection and false-positive metrics, core-parent association, area differences and signed field statistics. Compare the fixed K-means segmentation with independent labels and report the historical MorphACWE result on identical outer masks. Follow the [publication guide](PUBLICATION.md). Review QUALITY and ARM_QUAL conventions with HMI documentation before applying bit-specific exclusions. Repeat the [HARP membership check](ALIGNMENT.md#membership-check) on additional observations. Validate recovery on the production filesystem and confirm the intended retention period.

For a release candidate use `python -m pytest`, `ruff check ssc tests benchmarks` and `uv build`. Install the resulting wheel outside the source tree, execute `ssc example`, check `ssc verify` and validate its manifest. Update citation, metadata and checksum records for the exact released bytes. Add an ORCID only with consent. Recreate the DOI links once identifiers exist.

