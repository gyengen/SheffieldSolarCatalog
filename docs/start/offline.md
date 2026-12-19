# 3. Offline example

Now that your installation is verified, build your first sunspot catalogue using a built-in synthetic observation. Because this example generates a small test image locally, it lets you see how SSC measures spots and structures its output files without needing an internet connection or a JSOC account.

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
fig.savefig("first-example/spot.png", bbox_inches="tight")
```

Run the script from your activated `ssc` terminal:

```bash
python first_catalogue.py
```

SSC will create a synthetic continuum image and magnetogram, segment the test sunspot, compute its area and position, and save all results into a new `first-example/` folder.

## 2. Inspect the outputs

In your terminal, you should see **1 whole spot**, **1 umbra**, and a verification dictionary with `ok: True` and `gaps: 0`, confirming that every exported file was written cleanly and matches its recorded checksums.

Open `first-example/spot.png` (or `first-example/report.html` in your browser) to visually check the segmented sunspot:

![Synthetic sunspot with whole-spot and umbral contours](../assets/01_catalogue.png)

Inside `first-example/`, you will also find:

- **`catalog.csv`** — the main measurement table, containing one row per feature and image channel.
- **`regions.csv`** — active-region counts and totals.
- **`catalog.sqlite`** — a SQLite database containing the measurement tables, coverage log, and metadata.
- **`catalog_metadata.json`** — a provenance record describing the exact measurements, inputs, and settings used.

---

[Next: 4. Online example →](online.md)
