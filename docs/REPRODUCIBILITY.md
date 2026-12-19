# 6. Reproduce and share

Every streamed SSC run records the software version, model digest, input checksums, and scientific options needed to reproduce or audit your results.

## 1. Save and replay a portable recipe

A portable plan (`run_config.json`) stores your scientific and output options—such as dates, cadence, columns, formats, and quality policy—while omitting private paths and credentials.

Save a plan without running it, or load an existing `run_config.json` from any completed run directory to replay it on another machine:

```python
import ssc

# Save a portable recipe from a plan
request = ssc.plan(
    "2023-07-01 11:59:23",
    "2023-07-01 14:59:23",
    cadence=60,
    formats=("sqlite", "png"),
    columns=["lat_deg", "lon_deg", "area_msh", "quality_flags"],
    out_dir="sample",
)
request.save_config("sample-plan.json")

# Replay the recipe into a fresh directory
restored = ssc.load_config("sample-plan.json", out_dir="second-run", data_dir="hmi")
restored.run()
```

You can also replay any saved `run_config.json` directly from the command line:

```bash
ssc replay sample/run_config.json --out-dir sample-repeat --data-dir hmi
ssc verify sample-repeat
```

When replaying a run that used a specific U-Net checkpoint, `ssc.load_config()` checks that the SSC version, source digest, and `SSC_UNET_MODEL_SHA256` match the recorded run. For an exact local comparison, also point `data_dir` to the preserved raw FITS files so JSOC does not serve updated records.

## 2. Provenance files included in every run

Each run directory includes four files to keep with your research records:

| File | Purpose |
| --- | --- |
| `run_config.json` | Portable scientific and export configuration for `ssc.load_config()` / `ssc replay`. |
| `catalog_metadata.json` | Full manifest with field definitions, software/model versions, slot coverage, and SHA-256 digests of all inputs and outputs. |
| `METHODS.md` | Auto-generated plain-text summary of the methods, coverage, and experimental labels for this run (also printable via `ssc methods <out_dir>`). |
| `CITATION.bib` | BibTeX entries for SSC and the segmentation methods (also printable via `ssc cite --bibtex`). |

> **Before sharing:** Review `catalog_metadata.json` and `.ssc/index.sqlite` if local filesystem paths are sensitive.

## 3. Checklist for archiving and comparing runs

When archiving a study or comparing two runs:

1. **Preserve the essentials:** Keep the full run directory, raw FITS inputs, `catalog_metadata.json`, `run_config.json`, and the pinned `unet_model.pth` checksum.
2. **Verify integrity and coverage:** Run `catalog.verify()` (`ok: True`) and inspect `catalog.coverage()` and `catalog.failure_table()` before pooling tables.
3. **Check method identifiers:** Confirm `method.umbra` in `catalog_metadata.json` (current runs record `relative_contrast_v1` with `minimum_relative_contrast=0.15`) and `area_method` (`spherical_jacobian_v1`) match across runs.

---

Continue to the [Examples](../gallery/index.md) to explore worked scientific analyses on the 1 July 2023 observation.
