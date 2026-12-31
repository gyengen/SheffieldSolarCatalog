# 6. Reproduce and share

Every streamed SSC run (`streaming=True`, the default) records the software version, model digest, input checksums, and scientific options needed to reproduce or audit your results.

## 1. Provenance files included in every run

When `request.run()` finishes (such as your `research-july/` run from Step 2), SSC writes four provenance files into the output directory:

| File | Purpose |
| --- | --- |
| `run_config.json` | Portable scientific and export configuration for replaying the run. |
| `catalog_metadata.json` | Full manifest with field definitions, software/model versions, slot coverage, and SHA-256 digests of all inputs and outputs. |
| `METHODS.md` | Auto-generated plain-text summary of the methods, coverage, and status labels for this run (also printable via `ssc methods <out_dir>`; `0.4.x` runs retain `experimental` tags in runtime metadata for schema compatibility). |
| `CITATION.bib` | BibTeX entries for SSC and the segmentation method papers (`ssc cite --bibtex` prints the SSC software entry). |

> **Before sharing:** `catalog_metadata.json` already omits your JSOC email and local FITS/checkpoint paths (review OS/package environment details if sensitive). By contrast, `.ssc/index.sqlite` stores full local filesystem paths, so share exported tables and `catalog_metadata.json` rather than `.ssc/`.

## 2. Replay a run or save a portable recipe

You can replay any completed run into a fresh output directory from the command line using its `run_config.json`:

```bash
ssc replay research-july/run_config.json --out-dir july-repeat --data-dir hmi
ssc verify july-repeat
```

> **Replaying strictly offline against preserved FITS files:** If `run_config.json` records `"source": "JSOC"`, replaying into a fresh `out_dir` will still query JSOC unless you either save the recipe with `local=True` (`"source": "local"`) or enable offline mode (`ssc.configure(offline=True)`) before replaying.

You can also save a portable recipe **before** running a plan, and load it later in Python with `ssc.load_config()`:

```python
import ssc

# Save a portable local recipe without running it yet (raises FileExistsError if file exists)
request = ssc.plan(
    start="2023-07-01 11:59:23",
    end="2023-07-01 14:59:23",
    cadence=60,
    local=True,
    data_dir="hmi",
    formats=("sqlite", "png"),
    columns=["lat_deg", "lon_deg", "area_msh", "quality_flags"],
)
request.save_config("sample-plan.json")

# Load, check blockers, and execute the recipe in a fresh directory
restored = ssc.load_config("sample-plan.json", out_dir="second-run", data_dir="hmi")
preview = restored.summary()
if preview["blockers"]:
    raise RuntimeError(preview["blockers"])
restored.run()
```

`ssc.load_config()` checks that your installed SSC version and `source_sha256` match the recorded recipe immediately, and `restored.summary()` / `restored.run()` verify that the active U-Net checkpoint matches the recorded `checkpoint_sha256` (using `ssc/models.json`, or `SSC_UNET_MODEL_SHA256` when overriding weights).

## 3. Checklist for archiving and comparing runs

When archiving a study or comparing two runs:

1. **Preserve the essentials:** Keep the full run directory (which includes `catalog_metadata.json`, `run_config.json`, `METHODS.md`, and `CITATION.bib`), your raw FITS archive (`data_dir`), and the pinned `unet_model.pth` checksum.
2. **Verify integrity and coverage:** Confirm `'ok': True` and `'gaps': 0` in `catalog.verify()` and inspect `catalog.coverage()` and `catalog.failure_table()` before pooling tables.
3. **Check method identifiers:** Confirm `method.umbra.screen` (`"relative_contrast_v1"` with `method.umbra.minimum_relative_contrast == 0.15`) and `method.area` (`"spherical_jacobian_v1"`, matching the `area_method` table column) agree across runs in `catalog_metadata.json`.

---

[Research workflow](guide/index.md) · [← 5. Long runs and recovery](STREAMING.md) · [7. Example workflow (offline notebook)](gallery/01_catalogue.ipynb) · [Next: 8. Running on HPC and Slurm →](guide/hpc.md)
