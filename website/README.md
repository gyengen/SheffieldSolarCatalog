# SSC documentation preview

Build from the repository root using Python 3.12 in a separate environment.

```bash
python -m venv .venv-docs
source .venv-docs/bin/activate
python -m pip install . -r website/requirements.txt
python website/build.py
python -m http.server 8000 --bind 127.0.0.1 --directory build/website/site
```

Open [the local preview](http://127.0.0.1:8000/). The GitHub Actions workflow produces the same static files as an artifact. It has read-only repository access and no deployment step. The configured Pages URL supplies canonical links for a future release.

## Editing the site

The shared notice in `website/overrides/main.html` identifies SSC as under development. The build checks every documentation page for this notice. When the software is ready for stable release, update the template, the build check, the site description and the homepage version label together.

Edit navigation in `zensical.toml`, content in `docs/` and styling and interactions in `website/assets/`. The builder replaces `build/website/` on each run. It stages the existing testing, verification and changelog pages, resolves repository links and generates four reference pages from the public API. Reinstall SSC after changing its source.

## Updating the API reference

Edit `website/api.md` for explanations and examples. Each entry starts with `## name | Task description` and includes a fenced Python example. Keep the public name in exactly one group in `website/build.py`. The build checks coverage against the installed package's `ssc.__all__` (excluding the version constant), derives call signatures with `inspect` and includes class members from mkdocstrings.

The builder checks direct `ssc.name(...)` calls for valid argument names and counts. These static checks do not run the examples or validate values, forwarded options or method calls. Exercise changed examples separately in a temporary working directory. The download example contacts JSOC. The HMI examples use the file layout and output directory from Getting started.

The build executes both trusted notebooks in `examples/` with the installed package in separate temporary directories. It captures figures, tables and printed results, and distributes the unexecuted source notebooks. The examples use generated data. The build needs no JSOC credentials, model weights, GPU or FITS archive.

## Reproducing the homepage figures

The checked-in solar images are derived from the [July 2023 SDO/HMI reference observation](../docs/science/index.md#reference-observation). To regenerate them, install the neural dependencies with `python -m pip install ".[nn]"`, set `SSC_UNET_CHECKPOINT` to the verified [U-Net checkpoint](../docs/MODEL_RELEASE.md) and prepare a directory containing only that slot, with observations under `obs/` and bitmaps under `harp/`.

```bash
python website/figures.py /path/to/one_slot
```

The script verifies the input checksums, runs CPU inference and replaces four assets. Review the image changes and rebuild. The disc is rotated for display, contrast enhanced, binned and coloured. The region images share the SSC crop. The colours and outlines are for visual inspection. Use the original masks and calibrated data for measurements.
