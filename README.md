# Sheffield Solar Catalog (SSC)

**[Project website and documentation](https://gyengen.github.io/SheffieldSolarCatalog/)**

> **Release `0.4.7`:** Pre-1.0 release: interfaces and schemas may still evolve before `1.0`. Optional potential-field extrapolation products are experimental.

The Sheffield Solar Catalog (SSC) is an open-source Python library (Python 3.10+) for the automated identification, segmentation, and characterisation of sunspots in observations from the Helioseismic and Magnetic Imager (HMI) aboard NASA's Solar Dynamics Observatory (SDO), paired with a shared [Catalogue](https://gyengen.github.io/SheffieldSolarCatalog/catalogue/) ([`catalog-v0.2`](https://doi.org/10.5281/zenodo.25895431) preview live on Zenodo; full 12-minute 2010–2026 archive in production) and a browser-based [Static Explorer](https://gyengen.github.io/SheffieldSolarCatalog/explorer/).

SSC combines deep-learning whole-spot segmentation (U-Net), deterministic intensity clustering for umbral cores, spherical surface-area geometry, and reproducible streaming catalogues.

## Key features

- Interactive [Static Explorer](https://gyengen.github.io/SheffieldSolarCatalog/explorer/) and shared Parquet [Catalogue](https://gyengen.github.io/SheffieldSolarCatalog/catalogue/) ([`catalog-v0.2`](https://doi.org/10.5281/zenodo.25895431) preview live on Zenodo).
- Automated whole-spot and umbra segmentation on SDO/HMI observations.
- Geometrical, morphological, intensity, and line-of-sight-derived magnetic measurements.
- Active-region summaries (`regions` and `regions_enriched`) and optional experimental potential-field modelling.
- Configurable data products (`CSV`, `SQLite`, `Parquet`, `FITS`, `PNG`, `PDF`, and `HTML`).
- CPU and CUDA GPU processing.
- Reproducible, checksum-verified, and resumable streaming workflows.
- Integrated verification suites (`ssc self-test`).
- Optional [benchmarking and profiling guide](https://gyengen.github.io/SheffieldSolarCatalog/performance/) with downloadable reference results.

## Quick start

```bash
conda create -n ssc python=3.12 -y
conda activate ssc
python -m pip install "sheffield-solar-catalog[nn]"
ssc download-model
ssc doctor
```

Build an offline synthetic practice catalogue in Python:

```python
import ssc

catalog = ssc.example("first-example", formats=("csv", "sqlite", "html"))
print(len(catalog.spots()), len(catalog.umbrae()), catalog.verify())
```

See the [Getting started guide](https://gyengen.github.io/SheffieldSolarCatalog/start/) for full installation, verification, and real SDO/HMI walkthroughs.

## Documentation

The [SSC website](https://gyengen.github.io/SheffieldSolarCatalog/) provides the Catalogue guide, Static Explorer, Getting started, Research workflow, Case studies, Scientific methods, Python API, Reference, Verification, Known issues, Performance, and AI and Scientific Integrity documentation.

## Citation

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25655550.svg)](https://doi.org/10.5281/zenodo.25655550)

If you use SSC in your research, please cite the software using the Zenodo concept DOI ([10.5281/zenodo.25655550](https://doi.org/10.5281/zenodo.25655550)), [CITATION.cff](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CITATION.cff), or `ssc.cite(format="bibtex")`.

## Community and contributing

- **Questions, workflows, and scientific feedback:** [GitHub Discussions](https://github.com/gyengen/SheffieldSolarCatalog/discussions)
- **Bug reports and feature requests:** [GitHub Issues](https://github.com/gyengen/SheffieldSolarCatalog/issues)
- **Collaborations and direct contact:** [n.g.gyenge@sheffield.ac.uk](mailto:n.g.gyenge@sheffield.ac.uk)

Contributions are welcome; see [CONTRIBUTING.md](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CONTRIBUTING.md).

## Licence

The SSC core is licensed under the [BSD 2-Clause Licence](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/LICENSE).

Model implementations, trained weights, and third-party components have separate licensing terms. See [THIRD_PARTY_NOTICES.md](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/THIRD_PARTY_NOTICES.md) and [Licensing and reuse](https://gyengen.github.io/SheffieldSolarCatalog/about/licensing/) for details.
