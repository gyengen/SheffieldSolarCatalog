# About the Sheffield Solar Catalog

The Sheffield Solar Catalog (SSC) is an open-source research project developed at the University of Sheffield that publishes a shared SDO/HMI sunspot catalogue, an interactive browser Explorer, and an open-source Python library for building reproducible sunspot catalogues from observations made by the Helioseismic and Magnetic Imager (HMI) aboard NASA's Solar Dynamics Observatory (SDO).

A spot count alone cannot show where a boundary was drawn, which umbrae share a parent, or how an incomplete observation affected a result. SSC keeps masks, observation identifiers, and measurement definitions together so researchers can inspect and reproduce every step.

## Authors

- **Norbert G. Gyenge** ([ORCID](https://orcid.org/0000-0003-0464-1537)) — Solar Physics and Space Plasma Research Centre (SP2RC), School of Mathematical and Physical Sciences, The University of Sheffield, UK
- **Jing Chen** ([ORCID](https://orcid.org/0009-0005-8109-1497)) — School of Data Science, Qingdao University of Science and Technology, China
- **Yimin Wang** ([ORCID](https://orcid.org/0000-0002-8835-3825)) — School of Data Science, Qingdao University of Science and Technology, China
- **Ye Jiang** ([ORCID](https://orcid.org/0000-0002-6683-0205)) — School of Data Science, Qingdao University of Science and Technology, China
- **Jiajia Liu** ([ORCID](https://orcid.org/0000-0003-2569-1840)) — University of Science and Technology of China, Hefei, China
- **Chenghua Lin** ([ORCID](https://orcid.org/0000-0003-3454-2468)) — Department of Computer Science, The University of Manchester, UK
- **Robertus Erdélyi** ([ORCID](https://orcid.org/0000-0003-3439-4127)) — Solar Physics and Space Plasma Research Centre (SP2RC), School of Mathematical and Physical Sciences, The University of Sheffield, UK

## Versioning

SSC uses semantic release numbering with Python-compatible PEP 440 pre-release and development suffixes. Minor versions identify substantial improvements, patch versions identify compatible fixes, `.devN` identifies development snapshots, and `aN`/`bN`/`rcN` identify pre-release candidates towards a formal release. Before 1.0, incompatible API or catalogue schema changes are identified through minor version increases and documented explicitly. See the [versioning policy](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CONTRIBUTING.md#versioning-and-releases) and [release history](../../CHANGELOG.md).

## Cite your analysis

Record `software_version`, `settings.source_sha256`, `model.checkpoint_sha256`, and `run_id` from `catalog_metadata.json`. A catalogue citation identifies the run separately from the software. To obtain the software citation for your installed version, run:

```python
import ssc

print(ssc.cite())
```

- **Zenodo archive:** Concept DOI [10.5281/zenodo.25655550](https://doi.org/10.5281/zenodo.25655550) (all versions) · `v0.4.0` DOI [10.5281/zenodo.25655551](https://doi.org/10.5281/zenodo.25655551)
- [Software citation (CFF)](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CITATION.cff) · [BibTeX](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CITATION.bib)
- Chen et al. (2025), [A Bias-free Deep Learning Approach for Automated Sunspot Segmentation](https://doi.org/10.3847/1538-4357/adac5e).
- Wang et al. (2026), [A Deep Learning Approach for Automated Total Sunspot Number Estimation](https://doi.org/10.3847/1538-4357/ae22d6).

## Data and contributions

Solar observations courtesy of NASA/SDO and the HMI science team. The project uses [JSOC](https://jsoc.stanford.edu/) data and a [reference implementation and observation archive](https://github.com/cjing00923/Automated-Sunspot-Segmentation). Follow the applicable data acknowledgement requirements when publishing your results.

See [Licensing and reuse](licensing.md) for copyright, core and model licences, third-party notices, and redistribution terms, and our [Code of Conduct](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CODE_OF_CONDUCT.md) and [Contributing guide](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CONTRIBUTING.md) before opening an issue or pull request.

## Community and contact

- **Questions, workflows, and results:** Start a thread in [GitHub Discussions](https://github.com/gyengen/SheffieldSolarCatalog/discussions) (Q&A, sharing catalogues or papers, and scientific feedback).
- **Bug reports and feature requests:** [Open an issue](https://github.com/gyengen/SheffieldSolarCatalog/issues) with your SSC version, platform, observation time, and a minimal reproducer (remove personal email addresses, private filesystem paths, and credentials before posting).
- **Collaborations and direct enquiries:** Contact the lead maintainer at [n.g.gyenge@sheffield.ac.uk](mailto:n.g.gyenge@sheffield.ac.uk).
