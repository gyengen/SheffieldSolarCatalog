# Research release checklist

The package is a local research preview. No public release or repository tag is implied by the version.

| Object | Included | Still needed for publication |
|---|---|---|
| Software | Version, source distribution, wheel, CLI, citation file, tests, locked environments and CI definition | Confirm contributor names and verify the [core licence and separate notices](about/licensing.md) in both distributions. Publish a matching tag and archive with a version DOI. Run CI and repeat on a second machine |
| Model | Architecture, model card, trusted HTTPS cache workflow, release assets with verified sizes and SHA-256 | Persistent archival identifier, redistribution terms, training/evaluation provenance |
| Catalogue | Versioned schema, units, local feature IDs, WCS, source identities, hashes, coverage and execution segments | Deposit a validated reference run and data dictionary with rights, funding, access details, identifiers and related software/model links |
| Scientific evidence | Offline fixture, real alignment, regional conversion and area comparisons, CPU tile parity | Evaluate whole spots and cores separately on labelled, independent observations. Include quiet cases, pores, crowded regions, seams, missing data, overlaps, orientations and limb distances |
| Performance | CPU instrumentation and synthetic test reports, bounded model cache and optional device merge | Confirm CUDA correctness and low-memory recovery with real weights. Record hardware, versions and repeat timings before making speed claims |

For the validation study, predeclare mask overlap, detection and false-positive metrics, core-parent association, area differences and signed field statistics. Compare the fixed K-means segmentation with independent labels and report the historical MorphACWE result on identical outer masks. Follow the [publication guide](PUBLICATION.md). Review QUALITY and ARM_QUAL conventions with HMI documentation before applying bit-specific exclusions. Repeat the [HARP membership check](ALIGNMENT.md#membership-check) on additional observations. Validate recovery on the production filesystem and confirm the intended retention period.

For a release candidate use `python -m pytest`, `ruff check ssc tests` and `uv build`. Install the resulting wheel outside the source tree, execute `ssc example`, check `ssc verify` and validate its manifest. Update citation, metadata and checksum records for the exact released bytes. Add an ORCID only with consent. Recreate the DOI links once identifiers exist.


The SSC core uses BSD-2-Clause. U-Net implementation and weight redistribution is confirmed under BSD-2-Clause. YOLO checkpoint redistribution is confirmed subject to AGPL-3.0; audit the integration boundary before merging. Update the registry and release notes together.

## Archived model release instructions (dev9)

These notes predate the published assets. For current installation instructions, see [model installation](MODEL_RELEASE.md).

1. Confirm rights, attribution and paper checkpoint identities. Keep the weights private until cleared. The source tree ignores *.pt and *.pth files.
2. Use the repository `gyengen/SheffieldSolarCatalog`, or edit the two download addresses before tagging if the target changes. Create a separate GitHub Release with the exact tag `models-2026-12-15`. Attach the original files individually as `unet_model.pth` and `yolo_model.pt` with the registry and checksums. A ZIP cannot substitute for the raw U-Net asset.
3. Check the public download in a disposable empty cache. Compare both SHA-256 values with the Git-tracked registry. Mark hosting as published in the metadata only after verification. Archive the authorised models with a version-specific DOI and keep previous releases accessible. For new bytes assign a new tag, digest and artifact ID.
4. Tag the code independently as `v0.2.0.dev9`. The supplied wheel has been built with the proposed URL. Rebuild if any source or registry field changes. The GitHub URL is an address reservation in the code only. No external record has been created.

```bash
unset SSC_UNET_MODEL_URL SSC_UNET_CHECKPOINT SSC_UNET_MODEL_SHA256
export SSC_MODEL_CACHE_DIR="$(mktemp -d)"
python -c 'from ssc.neural import ensure_checkpoint; print(ensure_checkpoint())'
```
