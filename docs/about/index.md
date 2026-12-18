# About the Sheffield Solar Catalog

SSC is a research Python library for building sunspot catalogues from observations made by the Helioseismic and Magnetic Imager (HMI) aboard NASA’s Solar Dynamics Observatory (SDO).

A count alone cannot show where a spot boundary was drawn, which umbrae share a parent or how an incomplete observation affected a result. SSC keeps the masks, observation identifiers and measurement definitions together so researchers can revisit those decisions.

## Cite your analysis

Record the package version, commit, model SHA-256 and run ID. A catalogue citation identifies the run separately from the software. To obtain the citation for your installed version, run

```python
import ssc
print(ssc.cite())
```

- [Software citation](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CITATION.cff) · [BibTeX](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CITATION.bib)
- Chen et al. (2025), [A Bias-free Deep Learning Approach for Automated Sunspot Segmentation](https://doi.org/10.3847/1538-4357/adac5e).
- Wang et al. (2026), [A Deep Learning Approach for Automated Total Sunspot Number Estimation](https://doi.org/10.3847/1538-4357/ae22d6).

## Data and contributions

Solar observations courtesy of NASA/SDO and the HMI science team. The project uses [JSOC](https://jsoc.stanford.edu/) data and a [reference implementation and observation archive](https://github.com/cjing00923/Automated-Sunspot-Segmentation). Follow the applicable data acknowledgement requirements when publishing your results.

The SSC core is © 2026 Norbert G. Gyenge under BSD-2-Clause. See [licensing and reuse](licensing.md) for the separate model terms. Read the [core licence](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/LICENSE) and [third-party acknowledgements](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/THIRD_PARTY_NOTICES.md) before redistribution.

[Report an issue](https://github.com/gyengen/SheffieldSolarCatalog/issues) with your version, platform, input time and a minimal reproducer. Remove personal addresses, private paths and credentials first.
