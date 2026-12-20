# About the Sheffield Solar Catalog

The Sheffield Solar Catalog (SSC) is an open-source research Python library developed at the University of Sheffield for building reproducible sunspot catalogues from observations made by the Helioseismic and Magnetic Imager (HMI) aboard NASA's Solar Dynamics Observatory (SDO).

A spot count alone cannot show where a boundary was drawn, which umbrae share a parent, or how an incomplete observation affected a result. SSC keeps masks, observation identifiers, and measurement definitions together so researchers can inspect and reproduce every step.

## Cite your analysis

Record the package version, `source_sha256`, checkpoint SHA-256 (`model.checkpoint_sha256`), and `run_id` from `catalog_metadata.json`. A catalogue citation identifies the run separately from the software. To obtain the software citation for your installed version, run:

```python
import ssc

print(ssc.cite())
```

- [Software citation (CFF)](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CITATION.cff) · [BibTeX](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/CITATION.bib)
- Chen et al. (2025), [A Bias-free Deep Learning Approach for Automated Sunspot Segmentation](https://doi.org/10.3847/1538-4357/adac5e).
- Wang et al. (2026), [A Deep Learning Approach for Automated Total Sunspot Number Estimation](https://doi.org/10.3847/1538-4357/ae22d6).

## Data and contributions

Solar observations courtesy of NASA/SDO and the HMI science team. The project uses [JSOC](https://jsoc.stanford.edu/) data and a [reference implementation and observation archive](https://github.com/cjing00923/Automated-Sunspot-Segmentation). Follow the applicable data acknowledgement requirements when publishing your results.

See [Licensing and reuse](licensing.md) for copyright, core and model licences, third-party notices, and redistribution terms.

[Report an issue](https://github.com/gyengen/SheffieldSolarCatalog/issues) with your SSC version, platform, observation time, and a minimal reproducer. Remove personal email addresses, private filesystem paths, and credentials before posting.
