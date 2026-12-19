# 5. Reproduce and share

Every streamed SSC run records the software version, model digest, input checksums, and scientific options needed to reproduce or audit your results.

## 1. Provenance files included in every run

When `request.run()` finishes (such as your `research-july/` run from Step 2), SSC writes four provenance files into the output directory:

| File | Purpose |
| --- | --- |
| `run_config.json` | Portable scientific and export configuration for replaying the run. |
| `catalog_metadata.json` | Full manifest with field definitions, software/model versions, slot coverage, and SHA-256 digests of all inputs and outputs. |
| `METHODS.md` | Auto-generated plain-text summary of the methods, coverage, and experimental labels for this run (also printable via `ssc methods <out_dir>`). |
| `CITATION.bib` | BibTeX entries for SSC and the segmentation methods (also printable via `ssc cite --bibtex`). |

> **Before sharing:** Review `catalog_metadata.json` and `.ssc/index.sqlite` if local filesystem paths are sensitive.

## 2. Replay a run or save a portable recipe

You can replay any completed run into a fresh output directory from the command line using its `run_config.json`—for example, using `research-july/run_config.json`:

```bash
ssc replay research-july/run_config.json --out-dir july-repeat --data-dir hmi
ssc verify july-repeat
```

You can also save a portable recipe **before** running a plan, and load it later in Python with `ssc.load_config()`:

```python
import ssc

# Save a portable recipe without running it yet
request = ssc.plan(
    "2023-07-01 11:59:23",
    "2023-07-01 14:59:23",
    cadence=60,
    formats=("sqlite", "png"),
    columns=["lat_deg", "lon_deg", "area_msh", "quality_flags"],
)
request.save_config("sample-plan.json")

# Load and execute the recipe in a fresh directory
restored = ssc.load_config("sample-plan.json", out_dir="second-run", data_dir="hmi")
restored.run()
```

When replaying a run that used a specific U-Net checkpoint, `ssc.load_config()` checks that the SSC version, source digest, and `SSC_UNET_MODEL_SHA256` match the recorded run. For an exact local comparison, point `data_dir` to your preserved raw FITS files so JSOC does not serve updated records.

## 3. Checklist for archiving and comparing runs

When archiving a study or comparing two runs:

1. **Preserve the essentials:** Keep the full run directory, raw FITS inputs, `catalog_metadata.json`, `run_config.json`, and the pinned `unet_model.pth` checksum.
2. **Verify integrity and coverage:** Run `catalog.verify()` (`ok: True`) and inspect `catalog.coverage()` and `catalog.failure_table()` before pooling tables.
3. **Check method identifiers:** Confirm `method.umbra` in `catalog_metadata.json` (current runs record `relative_contrast_v1` with `minimum_relative_contrast=0.15`) and `area_method` (`spherical_jacobian_v1`) match across runs.

---

[Next: 6. Example workflow →](gallery/01_catalogue.ipynb) · Or continue to the [Case studies](gallery/index.md) to explore worked scientific recipes on the 1 July 2023 observation.
