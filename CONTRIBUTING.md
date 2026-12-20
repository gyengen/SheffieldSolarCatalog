# Contributing

Contribute original SSC core code under [BSD-2-Clause](LICENSE). Identify any third-party code, weights or data and provide the applicable permissions and notices for review. See the [component guide](docs/about/licensing.md) and our [Code of Conduct](CODE_OF_CONDUCT.md).

Use a separate environment and install `python -m pip install ".[dev]"`. Run `python -m pytest` and `ruff check ssc tests`. See [Testing](TESTING.md) for per-case instructions and [Reproducibility](docs/REPRODUCIBILITY.md) for optional PyTorch and real-data checks.

For a bug report include the SSC version, failing stage, relevant flags, a minimal reproducer and a redacted traceback. Avoid sharing credentials, signed URLs or private paths. For a scientific change include a labelled comparison or an independent analytic test. Document effects on polarity, units, coordinate frames, mask boundaries and downstream keys. Version any change in scientific meaning and preserve prior reference results.

For a locked developer environment use `uv sync --frozen --extra dev`, `uv run --frozen --extra dev python -m pytest -q` and `uv build`. For Linux Python 3.12 CPU inference, `uv pip install --torch-backend cpu -r environments/linux-py312-cpu.txt` followed by `uv pip install --no-deps .` uses the resolved specification. CUDA 13.0 has a separate specification; check driver compatibility, memory and numerical parity on the target device.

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

The shared notice in `website/overrides/main.html` identifies SSC as under development. The build checks every documentation page for this notice. When the software is ready for stable release, update the template, the build check, the site description and the homepage version label together.

Edit navigation in `zensical.toml`, content in `docs/` and styling and interactions in `website/assets/`. The builder replaces `build/website/` on each run. It stages the existing testing, verification and changelog pages, resolves repository links and generates four reference pages from the public API. Reinstall SSC after changing its source.

### Updating the API reference

Edit `website/api.md` for explanations and examples. Each entry starts with `## name | Task description` and includes a fenced Python example. Keep the public name in exactly one group in `website/build.py`. The build checks coverage against the installed package's `ssc.__all__` (excluding the version constant), derives call signatures with `inspect` and includes class members from mkdocstrings.

The builder checks direct `ssc.name(...)` calls for valid argument names and counts. These static checks do not run the examples or validate values, forwarded options or method calls. Exercise changed examples separately in a temporary working directory. The download example contacts JSOC. The HMI examples use the file layout and output directory from Configuration and the User guide.

The build executes both trusted notebooks in `examples/` with the installed package in separate temporary directories. It captures figures, tables and printed results, and distributes the unexecuted source notebooks. The examples use generated data. The build needs no JSOC credentials, model weights, GPU or FITS archive.

### Reproducing the homepage figures

The checked-in solar images are derived from the [July 2023 SDO/HMI reference observation](docs/science/measurements.md#reference-observation). To regenerate them, install the neural dependencies with `python -m pip install ".[nn]"`, set `SSC_UNET_CHECKPOINT` to the verified [U-Net checkpoint](docs/MODEL_RELEASE.md) and prepare a directory containing only that slot, with observations under `obs/` and bitmaps under `harp/`.

```bash
python website/figures.py /path/to/one_slot
```

The script verifies the input checksums, runs CPU inference and replaces four assets. Review the image changes and rebuild. The disc is rotated for display, contrast enhanced, binned and coloured. The region images share the SSC crop. The colours and outlines are for visual inspection. Use the original masks and calibrated data for measurements.

### HMI examples

The gallery contains eight HMI tutorials. Each has one Python block and a reference result from the July 2023 catalogue. The builder checks that each block parses and collects the blocks into `gallery/hmi_examples.ipynb` in the built site. To verify the numerical examples, run that notebook next to the `july/` directory created by the [HMI walkthrough](docs/guide/index.md#start-with-one-hmi-observation), keeping the original FITS files accessible. The profile graphic uses the five `height_mm` and `mean_bh` pairs from the regional CPU example. Recheck the values, quality flags and figure together if the model changes.

The main navigation contains 36 pages. The build compares the titles, order and destinations of the homepage links with the rendered navigation, excluding Home. The strict build also checks that the feature tables cover the installed package's complete output column list.

After review, verify the approved GitHub Pages build, navigation, notebook downloads and under-development banner. The source branch and the deployed site have separate histories.
