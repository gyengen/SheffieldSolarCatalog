# 1. Install SSC and model

This step sets up a dedicated folder and Python environment for your work, installs the Sheffield Solar Catalog (SSC) package, and downloads the trained neural network used to detect sunspots.

## 1. Create a workspace and Conda environment

Start by opening a terminal (or Anaconda Prompt on Windows) in a folder where you want to keep your projects. Create a new directory called `ssc-work` and move into it. This keeps your scripts, downloaded observations, and generated catalogues organised in one place:

```bash
mkdir ssc-work
cd ssc-work
```

Next, create a fresh Conda environment named `ssc` with Python 3.12 and activate it. Using a dedicated environment prevents SSC's scientific libraries from conflicting with other Python projects on your computer:

```bash
conda create -n ssc python=3.12 -y
conda activate ssc
```

Once activated, your terminal prompt will show `(ssc)` at the beginning. Keep this terminal open. All commands in the remaining steps run inside `ssc-work` with the `ssc` environment active.

## 2. Install SSC

Now install the `sheffield-solar-catalog` package from PyPI. Including `[nn]` tells `pip` to also install PyTorch, which SSC needs to run the U-Net segmentation model on real solar images:

```bash
python -m pip install "sheffield-solar-catalog[nn]"
```

*(Omit `[nn]` if you only need the lightweight core without neural segmentation, or use `sheffield-solar-catalog[nn,parquet]` to add Parquet output support.)*

This download can be ~1–2.5 GB (mostly PyTorch) and may take several minutes while `pip` installs PyTorch alongside `astropy`, `sunpy`, `numpy`, and `pandas`. *(On Windows, PyPI installs a CPU-only PyTorch build by default; if you want NVIDIA GPU acceleration on Windows, install a CUDA-enabled PyTorch build from [pytorch.org](https://pytorch.org/get-started/locally/) in the same `ssc` environment.)*

## 3. Download the U-Net model

SSC uses a trained U-Net neural network (`unet_model.pth`, about 128 MB) to identify whole sunspots on SDO/HMI continuum images. Run the following command to download the model weights into your local cache:

```bash
ssc download-model
```

This checks whether the weights are already cached, downloads them if needed (there is no progress bar, so expect a brief pause on a first download), verifies their SHA-256 checksum, and prints the local path where the file is stored.

---

[Next: 2. Verify installation →](verify.md)
