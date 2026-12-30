# Contributing

## AI-assisted contributions and licensing

AI-assisted contributions are welcome under the same scientific, engineering, licensing and review standards as other contributions. Contributors and maintainers should explain how substantive changes were critically evaluated, including evidence and limitations, rather than supply a generic AI usage declaration. Document AI's substantive scientific role where relevant and comply with applicable external disclosure requirements. See [AGENTS.md](AGENTS.md) and the [AI and Scientific Integrity statement](https://gyengen.github.io/SheffieldSolarCatalog/ai/).

Contribute original SSC core code under [BSD-2-Clause](LICENSE). Identify any third-party code, weights or data and provide the applicable permissions and notices for review. See the [component guide](docs/about/licensing.md) and our [Code of Conduct](CODE_OF_CONDUCT.md).

## Development setup and checks

Use a separate environment and install `python -m pip install ".[dev]"`. Run `python -m pytest`, `ruff check ssc tests examples`, and `ruff format --check ssc tests examples`. See [Testing](TESTING.md) for per-case instructions and [Reproducibility](docs/REPRODUCIBILITY.md) for optional PyTorch and real-data checks.

For a locked developer environment use `uv sync --frozen --extra dev`, `uv run --frozen --extra dev python -m pytest -q` and `uv build`. For Linux Python 3.12 CPU inference, `uv pip install --torch-backend cpu -r environments/linux-py312-cpu.txt` followed by `uv pip install --no-deps .` uses the resolved specification. CUDA 13.0 has a separate specification; check driver compatibility, memory and numerical parity on the target device.

## Bug reports and scientific changes

For a bug report include the SSC version, failing stage, relevant flags, a minimal reproducer and a redacted traceback. Avoid sharing credentials, signed URLs or private paths. For a scientific change include a labelled comparison or an independent analytic test. Document effects on polarity, units, coordinate frames, mask boundaries and downstream keys. Version any change in scientific meaning and preserve prior reference results.

## Versioning and releases

SSC uses [Semantic Versioning](https://semver.org/) principles with [PEP 440](https://peps.python.org/pep-0440/) package version identifiers. While the major version is zero, the public API and catalogue schemas remain under development.

- Minor releases (`0.4.0`, for example) introduce meaningful new functionality or substantial improvements; before 1.0, use a minor increase for incompatible public API or catalogue schema changes.
- Patch releases (`0.3.1`, for example) contain compatible bug fixes. Explicitly document any resulting change to scientific measurements and preserve prior reference results.
- Development suffixes (`.dev1`, `.dev2`) identify successive development snapshots towards the same target release; PEP 440 pre-release suffixes (`a1`, `b1`, `rc1`) identify feature-frozen pre-release candidates for release-pipeline and distribution testing. Reset the suffix when the release number changes. Do not increment it for every commit; use Git history to track routine edits.
- Documentation-only website edits do not automatically require a package version bump. If publishing a changed package artifact, give it a unique version; never overwrite a released version.
- Version `1.0.0` marks the first stable public API. After 1.0, incompatible API changes require a major version increase.

For each release, update package metadata, the runtime version, the lockfile, citation metadata (`CITATION.cff` and `CITATION.bib`), README and changelog consistently. Record changes to physical definitions, units, coordinate conventions and scientific outputs regardless of the size of the version increment. Preserve historical version identifiers, source revisions and verification records. GitHub is the canonical source of truth for releases; see [packaging/RELEASING.md](packaging/RELEASING.md) for the automated tag-to-PyPI, Zenodo and conda-forge publishing workflow.

## Documentation build and maintenance

Build from the repository root using Python 3.12 in a separate environment.

```bash
python -m venv .venv-docs
source .venv-docs/bin/activate
python -m pip install . -r website/requirements.txt
python website/build.py
python -m http.server 8000 --bind 127.0.0.1 --directory build/website/site
```

Open [the local preview](http://127.0.0.1:8000/). The GitHub Actions workflow builds the static documentation.

### Editing the site

The top under-development banner has been removed from `website/overrides/main.html`, and the build checks that no unexpected announcement banner is rendered. When changing release stage, update the site description (`zensical.toml`), homepage release label (`docs/index.md`) and `README.md` status notice together.

Edit navigation in `zensical.toml`, content in `docs/` and styling and interactions in `website/assets/`. The builder replaces `build/website/` on each run. It stages the existing testing, verification and changelog pages, resolves repository links and generates four reference pages from the public API. Reinstall SSC after changing its source.

### Updating the API reference

Edit `website/api.md` for explanations and examples. Each entry starts with `## name | Task description` and includes a fenced Python example. Keep the public name in exactly one group in `website/build.py`. The build checks coverage against the installed package's `ssc.__all__` (excluding the version constant), derives call signatures with `inspect` and includes class members from mkdocstrings.

The builder checks direct `ssc.name(...)` calls for valid argument names and counts. These static checks do not run the examples or validate values, forwarded options or method calls. Exercise changed examples separately in a temporary working directory. The download example contacts JSOC. The HMI examples use the file layout and output directory from 1. Configuration reference and Research workflow.

The build executes the trusted notebook in `examples/` (`01_catalogue.ipynb`) with the installed package in a separate temporary directory. It captures figures, tables and printed results, and distributes the unexecuted source notebook. The example uses generated data. The build needs no JSOC credentials, model weights, GPU or FITS archive.

### Reproducing the reference solar figures

The checked-in solar images (`disc.jpg` on the homepage, plus `masks.png` and `field.png` in the documentation) are derived from the [July 2023 SDO/HMI reference observation](docs/science/measurements.md#reference-observation). To regenerate them, install the neural dependencies with `python -m pip install ".[nn]"`, set `SSC_UNET_CHECKPOINT` to the verified [U-Net checkpoint](docs/MODEL_RELEASE.md) and prepare a directory containing only that slot, with observations under `obs/` and bitmaps under `harp/`.

```bash
python website/figures.py /path/to/one_slot
```

The script verifies the input checksums, runs CPU inference and replaces four assets. Review the image changes and rebuild. The disc is rotated for display, contrast enhanced, binned and coloured. The region images share the SSC crop. The colours and outlines are for visual inspection. Use the original masks and calibrated data for measurements.

### HMI examples and case studies

The research workflow contains worked Python examples and reference results from the July 2023 catalogue. Recheck their values and figures against the corresponding catalogue and recorded settings when measurements change. When scientific definitions or potential-field algorithms change, recheck the affected case studies (for example, Case Studies 11 and 12 for potential-field modelling) and preserve historical version records alongside any updated archived data and figures.

The main navigation contains 60 pages across 11 top-level sections. The build compares the titles, order and destinations of the homepage links with the rendered navigation, excluding Home. The strict build also checks that the feature tables cover the installed package's complete output column list.

After review, verify the approved GitHub Pages build, navigation, notebook download and release status metadata. The source branch and the deployed site have separate histories.
