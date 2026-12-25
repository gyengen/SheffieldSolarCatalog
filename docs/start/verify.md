# 2. Verify installation

Before processing solar data, run two built-in checks to confirm that SSC can see your compute hardware, load the U-Net weights, and pass its core software tests.

## 1. Check device and model readiness

Run `ssc doctor` to inspect your local setup without making any network requests:

```bash
ssc doctor
```

This prints a short JSON summary showing your SSC version, Python environment, and model status. Check these four fields near the end of the output:

- **`device`** — shows whether SSC will run on `"cpu"` or an NVIDIA GPU (`"cuda:0"`).
- **`checkpoint`** — should read `"local"`, confirming that `unet_model.pth` was found in your cache.
- **`pinned`** — should read `true`, confirming that SHA-256 verification is active.
- **`blockers`** — should be an empty list (`[]`). If anything is listed here, it tells you what is missing before you continue.

## 2. Run the offline self-test

Next, run SSC's built-in verification suite in offline mode:

```bash
ssc self-test --offline
```

This runs ~160 automated checks (from the 174-case suite) covering numerical accuracy, coordinate geometry, catalogue exports, and loading the U-Net model on a small test input (expect ~1–3 minutes on CPU). Running with `--offline` skips checks that require contacting Stanford's JSOC server.

When the command finishes, it prints the path to an HTML report (saved inside `ssc_verification/`). Open `report.html` in your web browser:

- Seeing **Passed with limitations** is expected here: offline mode skips live JSOC acquisition checks, optional Parquet checks (if `pyarrow` is not installed), external full-resolution HMI checks, and CUDA checks on CPU-only machines.
- If you see **Failed** or **Incomplete**, expand the affected section in the report to see what went wrong and check [Troubleshooting](troubleshooting.md).

---

[Next: 3. Offline example →](offline.md)
