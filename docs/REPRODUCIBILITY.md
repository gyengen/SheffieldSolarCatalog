# Reproduce a run

The source distribution, trained weights and catalogue have distinct identities. Archive the full run directory, raw inputs, manifest, code and checksum-pinned weights. Protect the private index when sharing paths would disclose local details.

Check `method.umbra` in `catalog_metadata.json` before pooling catalogues. Dev18 records `relative_contrast_v1` with a minimum contrast of 0.15. Older runs using the histogram rule record peak height, prominence and distance. Use the original version for replay or process all inputs again with the same version to compare core counts, penumbra-only areas and mask-dependent magnetic measurements.

## Install and verify

```bash
uv sync --frozen --extra dev
uv run --frozen --extra dev python -m pytest -q
uv build
```

For Linux x86-64 Python 3.12, the `environments` directory includes resolved CPU and CUDA 13.0 inference specifications. Use the one appropriate to the machine with an isolated environment. For example, `uv pip install --torch-backend cpu -r environments/linux-py312-cpu.txt` followed by `uv pip install --no-deps .`. The CUDA list records a dependency solution. Driver compatibility, peak memory and numerical parity must still be checked on the target GPU. The general `uv.lock` covers the Python project and extras. Kept separately, a materialised run's `segments` identify the packages actually used.

The [testing guide](../TESTING.md) includes the offline area comparisons and an inventory of the 19 raw files needed for the full-resolution tests. Set `SSC_TEST_DATA` to a folder holding the matched HMI image pair and its HARP bitmaps. Run `python -m pytest -m external_hmi -v` from the source checkout for the full-disk versus regional magnetic-field comparison. PyTorch enables the network and tile tests. CUDA parity requires a compatible GPU. The `.github/workflows/test.yml` workflow installs a wheel outside the checkout. It requires no secrets.

## Plan, record and replay

```python
import ssc

request = ssc.plan("2023-07-01 11:59:23", "2023-07-01 14:59:23",
                   cadence=60, formats=("sqlite", "png"),
                   columns=["lat_deg", "lon_deg", "area_msh", "quality_flags"],
                   out_dir="sample", progress=True)
print(request.summary())
request.save_config("sample-plan.json")
restored = ssc.load_config("sample-plan.json", out_dir="second-run", data_dir="hmi")
print(restored.summary())
```

Planning performs local checks. Call `restored.run()` to execute. The plan estimates raw storage at 130 MiB per pending remote slot. Its estimated output size assumes five patches and two images per patch. It excludes HTML, optional field cubes and model summaries. For a new request, supply your own measured `seconds_per_slot` for an indicative time estimate. See [performance](performance.md) for the limits of such estimates. A resume estimate uses up to 24 previously recorded observations and excludes acquisition and final export. The live progress indicator counts completed sampling slots and estimates remaining time as they finish. The final publication step can take additional time.

Each streamed run includes three small files. `run_config.json` stores the science and product options. `CITATION.bib` contains the software entry and both method references. `METHODS.md` summarises that run, including incomplete coverage and experimental measurements. The manifest hashes all three. Check `catalog.verify()` and `catalog.failure_table()` before using them.

The recipe omits credentials, machine-specific paths, retry policy and interface options. Supply the output and raw directories at replay, and for JSOC set `JSOC_EMAIL` separately. `ssc.load_config` checks the SSC version and source digest. A completed trained run records the actual checkpoint digest. Set `SSC_UNET_MODEL_SHA256` to that value before replay. A plan saved before any inference has no observed model identity. A recipe by itself cannot guarantee identical JSOC records or floating-point results. Compare input digests, environments, coverage, mask labels and numerical results. Use the same preserved raw files for a controlled local comparison.

```bash
ssc example offline
ssc replay offline/run_config.json --out-dir offline-repeat
ssc verify offline-repeat
ssc methods offline-repeat
```

An explicit replay creates a new run. Resume instead with `ssc resume offline` to recover the existing run. Preserve the private index and raw data for recovery. A shared selection carries `selection.json` and references the parent run.

## Compare a result

Rehash files with `catalog.verify()`, compare coverage by requested slot, and match features by time, HARPNUM, NOAA and local labels. For repeated runs in one fixed environment the regression target is identical masks, IDs, parent links, valid counts and consistent measurement values. Inference checks require identical thresholded masks on fixed test tiles and a maximum absolute FP32 probability difference of 10⁻⁶. These are engineering checks. Define acceptance limits for real solar data and validate separately by limb position, area, crowding and instrument flags. Never treat synthetic timing or one observation as population-level evidence.

