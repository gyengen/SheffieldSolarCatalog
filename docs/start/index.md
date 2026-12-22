# Getting started

Set up the Sheffield Solar Catalog (SSC) on your computer, verify that your environment works, and produce your first sunspot catalogues—first with a fast offline test, then with a real SDO/HMI solar observation.

## Before you begin

You need:

- **Conda** (Miniconda or Anaconda) and **Git** (SSC requires Python 3.10+; we use Python 3.12 below).
- **Internet access** to install Python packages (including PyTorch, ~1–2.5 GB) and download the U-Net segmentation weights (~128 MB).
- **An email address registered with Stanford's Joint Science Operations Center (JSOC)** at [jsoc.stanford.edu](http://jsoc.stanford.edu/ajax/register_email.html)—only needed in **Step 4** to download real SDO/HMI observations.

A standard CPU is enough for all steps; an NVIDIA GPU is optional and used automatically if CUDA-enabled PyTorch is available.

## What you will do

| Step | Goal | Result |
| --- | --- | --- |
| [**1. Install SSC and model**](install.md) | Create a Conda environment, install SSC with neural network support, and download the U-Net weights. | A ready-to-use `ssc` environment. |
| [**2. Verify installation**](verify.md) | Run `ssc doctor` and the offline self-test suite. | Confirmation that your CPU/GPU, model, and core software work properly. |
| [**3. Offline example**](offline.md) | Build a catalogue from a built-in synthetic image without network or JSOC access. | Your first CSV/SQLite/HTML catalogue (`first-example/report.html`). |
| [**4. Online example**](online.md) | Configure your JSOC email and process a real SDO/HMI observation (1 July 2023, NOAA 13354). | A real solar catalogue (`july/`) and raw FITS archive (`hmi/`) ready for local analysis or [potential-field extrapolation](../POTENTIAL.md). |

[Start with Step 1: Install SSC and model →](install.md)

*(If anything fails along the way, see [Troubleshooting](troubleshooting.md).)*
