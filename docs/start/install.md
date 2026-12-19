# 1. Install SSC and model

This step sets up a dedicated folder and Python environment for your work, installs the Sheffield Solar Catalog (SSC) package, and downloads the trained neural network used to detect sunspots.

## 1. Create a workspace and Conda environment

Start by opening a terminal (or Anaconda Prompt on Windows) in a folder where you want to keep your projects. Create a new directory called `ssc-work` and move into it—this keeps your scripts, downloaded observations, and generated catalogues organised in one place:

```bash
mkdir ssc-work
cd ssc-work
```

Next, create a fresh Conda environment named `ssc` with Python 3.12 and activate it. Using a dedicated environment prevents SSC's scientific libraries from conflicting with other Python projects on your computer:

```bash
conda create -n ssc python=3.12 -y
conda activate ssc
```

Once activated, your terminal prompt will show `(ssc)` at the beginning. Keep this terminal open—all commands in the remaining steps run inside `ssc-work` with the `ssc` environment active.

## 2. Install SSC

Now install the `sheffield-solar-catalog` package from GitHub. Including `[nn]` tells `pip` to also install PyTorch, which SSC needs to run the U-Net segmentation model on real solar images:

```bash
python -m pip install "sheffield-solar-catalog[nn] @ git+https://github.com/gyengen/SheffieldSolarCatalog.git@master"
```

This may take a few minutes while `pip` downloads and installs PyTorch and SSC's astronomy dependencies (`astropy`, `sunpy`, `numpy`, and `pandas`). When it finishes, you will have both the `ssc` Python library and the `ssc` command-line tool available in your environment.

## 3. Download the U-Net model

SSC uses a trained U-Net neural network (`unet_model.pth`, about 128 MB) to identify whole sunspots on SDO/HMI continuum images. Run the following command to download the model weights into your local cache:

```bash
ssc download-model
```

This command checks whether the weights are already cached on your machine, downloads them if needed, verifies their SHA-256 checksum to ensure the file is intact, and prints the local path where the model is stored.

---

[Next: 2. Verify installation →](verify.md)
