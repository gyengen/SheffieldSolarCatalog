# 3. Offline example

Now that your installation is verified, build your first sunspot catalogue using a built-in synthetic observation. Because this example generates a small synthetic image locally (using a fixed intensity threshold rather than the U-Net model), it lets you see how SSC measures spots and structures its output files without an internet connection or a JSOC account.

## 1. Run the example

In your `ssc-work` folder, create a Python file named `first_catalogue.py` and paste in the code below. *(Avoid naming the file `ssc.py`, as Python would import your script instead of the installed `ssc` library.)*

```python
import ssc

# Generate a synthetic sunspot and export CSV, SQLite, and HTML outputs
catalog = ssc.example("first-example", formats=("csv", "sqlite", "html"))

# Print the number of detected features and verify file integrity
print("Whole spots:", len(catalog.spots()))
print("Umbrae:", len(catalog.umbrae()))
print(catalog.verify())

# Save a continuum plot with whole-spot and umbral contours
fig = catalog[0].plot()
fig.savefig("spot.png", bbox_inches="tight")
```

Run the script from your activated `ssc` terminal:

```bash
python first_catalogue.py
```

SSC creates a synthetic continuum image and magnetogram, segments the test sunspot, computes its area and position, and saves the catalogue into `first-example/`.

## 2. Inspect the outputs

In your terminal, you should see **1 whole spot**, **1 umbra**, and a verification dictionary with `'ok': True` and `'gaps': 0`, confirming that every exported file was written cleanly and matches its recorded checksums.

Open `spot.png` (or `first-example/report.html` in your browser—the report notes that this is a synthetic demonstration run without U-Net) to visually check the segmented sunspot:

![Synthetic sunspot with whole-spot and umbral contours](../assets/01_catalogue.png)

Inside `first-example/`, you will also find:

- **`catalog.csv`** — the main measurement table with 6 rows: one row for each of the three mask types (`whole_spot`, `umbra`, and `penumbra_only`) across both image channels (`continuum` and `magnetogram`).
- **`regions.csv`** — compact active-region counts and totals.
- **`regions_enriched.csv`** — 28-column enriched active-region table with centroids, spread bounds, ratios, and mean magnetic field.
- **`catalog.sqlite`** — a SQLite database containing the measurement tables, coverage log, and metadata.
- **`catalog_metadata.json`** — a provenance record describing the exact measurements, inputs, and settings used.

---

[Next: 4. Online example →](online.md)
