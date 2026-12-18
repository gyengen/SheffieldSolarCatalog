# Dev16.1 documentation audit

Review baseline is dev15 commit `3c5dbda`. This inventory covers the site, generated API reference and rendered examples. It does not evaluate scientific accuracy.

## Proposed navigation

| Section | Pages | What a reader can do |
|---|---:|---|
| Home | 1 | Inspect the observation, switch layers and browse eight output categories. |
| Getting started | 4 | Install SSC, configure it, obtain the model and process one HMI observation. |
| User guide | 4 | Work with a catalogue, choose parameters, recover a long run and reproduce it. |
| Examples | 3 | Open the gallery and two offline notebooks. |
| Scientific methods | 4 | Follow the measurement process, alignment, segmentation and optional magnetic modelling. |
| Data products | 2 | Choose formats and columns, then look up field definitions. |
| API reference | 4 | Find setup, processing, measurement and data type interfaces. |
| Verification | 3 | Read verification results, check a local installation and interpret limitations. |
| About | 2 | Cite SSC and review release history. |

The 27 retained pages keep their dev15 URLs. The installation page still links directly to the local self-test guide. The magnetic modelling guide remains in Scientific methods, with a link from Data products to its three optional tables. The homepage examples use the real July 2023 observation. Both executable notebooks use generated inputs.

## Pages kept in the repository

The site builder excludes the following documents from the published pages and search index. Old links to these four site routes will no longer resolve in this preview. Use the repository links below for historical evidence.

- [Publication planning](../docs/PUBLICATION.md) contains a dev8 evidence assessment predating the released weights.
- [Release checklist](../docs/RELEASE.md) now also holds the obsolete dev9 model publishing steps previously shown to users installing the model.
- [Development review](../docs/REVIEW.md) relates to dev1.
- [Validation study](../docs/VALIDATION.md) relates to dev8. The limitations page identifies the historical source alongside the current verification report.

## Findings for the following stages

| Stage | Finding and proposed action |
|---|---|
| 16.2 | Setup is split across four pages. Model installation assumes a local checkout for `.[nn]`, whereas the introductory page installs from GitHub. Align the commands, distinguish optional downloads from offline checks and provide recovery steps. |
| 16.3 | The four API groups are generated from public exports. Review signatures against the guide, add return types, exception guidance and a minimal example for each function. |
| 16.4 | Methods are dispersed across the alignment guide, model card, dictionary and potential field guide. Consolidate equations, assumptions and references, including the distinction between measured LOS and estimated radial field. |
| 16.5 | The 70-column dictionary mixes scientific categories with dev6 and dev7 headings. Organise by quantity and distinguish identifiers, quality flags and optional modelling tables. |
| 16.6 | The gallery has two offline notebooks and one HMI walkthrough. Develop the eight real-observation tutorials and revisit the second notebook’s reference to the internal publication guide. |
| 16.7 | The dev14 verification report covers 164 cases across seven suites. Separate controlled checks, observational checks and outstanding independent validation. Review dated dev9 wording on the limitations page. |
| 16.8 | The build currently produces a preview artifact. Review redirects for archived URLs, update the package homepage and README, and configure publication only after approval. |

## Scope

Stage 16.1 changes information architecture, cross-links and preview builds. The Python library, verification suite, scientific definitions, example notebooks and live deployment are unchanged. The preview branch builds documentation with read-only repository permissions.
