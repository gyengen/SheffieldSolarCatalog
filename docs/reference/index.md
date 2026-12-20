# Reference

Look up persistent configuration options, per-run parameters, output schemas, and command-line tools.

## Reference pages

| Section | What it covers |
| --- | --- |
| [**1. Configuration reference**](../CONFIGURATION.md) | Persistent defaults saved with `ssc.configure()`, environment variable overrides, precedence rules, and the local FITS folder layout. |
| [**2. Parameters reference**](../PARAMETERS.md) | Per-run arguments for `ssc.plan()` and `ssc.run()`, time-range rules, quality screening, output formats, and optional potential-field extrapolation. |
| [**3. Data dictionary**](../DATA_DICTIONARY.md) | Column presets, all 70 feature columns, active-region and model tables, coverage statuses, FITS extensions, and run directory layout. |

## Command-line interface (`ssc`)

SSC installs the `ssc` command for terminal workflows. Run `ssc <command> --help` for full options.

| Command | Purpose |
| --- | --- |
| `ssc doctor` | Check Python, PyTorch, compute device, and U-Net checkpoint status. |
| `ssc download-model` | Download and SHA-256-verify `unet_model.pth`. |
| `ssc self-test` | Run the bundled verification suites and write an HTML/JSON report. |
| `ssc example` | Generate an offline synthetic practice catalogue. |
| `ssc plan` / `ssc run` / `ssc resume` | Preview, execute, or resume a streaming HMI run. |
| `ssc inspect` / `ssc verify` / `ssc methods` | Inspect coverage, verify SHA-256 hashes, or print a run's methods summary. |
| `ssc replay` | Re-run a saved `run_config.json` recipe. |
| `ssc describe` / `ssc cite` | Print column definitions or software citations. |

## Related sections

- [Research workflow](../guide/index.md) — step-by-step setup, time-series runs, analysis, and reproducibility.
- [Python API](../api/index.md) — full function signatures, classes, and code examples.
