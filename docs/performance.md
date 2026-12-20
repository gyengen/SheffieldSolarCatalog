# Performance

**Standard cross-machine benchmarking is planned.** SSC already records per-stage timings for every streamed run and supports runtime estimation inside `ssc.plan()` and `ssc plan`.

## Estimating runtime for a study today

Processing time depends on active-region count, spot complexity, compute device (CPU vs. CUDA), optional potential-field modelling, and figure exports. For a long time series, run a short representative sample first, read its elapsed time per slot from `catalog_metadata.json` (`observations[].seconds`) or `report.html`, and pass that rate into `summary(seconds_per_slot=...)`:

```python
import ssc

request = ssc.plan(
    start="2023-07-01 11:59:23",
    end="2023-07-03 11:59:23",
    cadence=60,
    out_dir="study-run",
)
# Estimate total runtime using a measured rate (for example, 18 seconds per slot)
preview = request.summary(seconds_per_slot=18)
print("Slots:", preview["slots"], "Estimated seconds:", preview["estimated_remaining_seconds"])
```

From the command line, pass `--seconds-per-slot 18` to `ssc plan`. When resuming an existing run directory, `request.summary()` automatically estimates the rate from up to 24 previously completed observations.

## Practical levers for faster runs

- **GPU inference:** Set `device="cuda"` (or `"auto"` on a CUDA-enabled PyTorch install) to accelerate 16-tile full-disc U-Net inference.
- **Regional magnetogram conversion:** Keep `full_disk=False` (the default) so radial field conversion runs only on numbered HARP cutouts rather than the entire 4096 × 4096 magnetogram.
- **Lighter output formats:** For large multi-day runs, prefer `"csv"`, `"parquet"`, or `"sqlite"` over per-region `"png"`, `"pdf"`, and `"fits"` exports unless images are needed.
- **Memory & thread control:** Use `OMP_NUM_THREADS` / `OPENBLAS_NUM_THREADS` on shared HPC nodes, and call `ssc.clear_model_cache()` to release in-memory PyTorch model references when switching workloads.

## Planned fixed-observation benchmark

A standardised benchmark using the [1 July 2023 SDO/HMI reference observation](science/measurements.md#reference-observation) (one 4096 × 4096 continuum image, one magnetogram, and 17 HARP bitmaps including 10 numbered patches) is planned to report comparable numbers across hardware:

| Question | Planned measurement |
| --- | --- |
| How long does processing take? | Elapsed time and per-stage breakdown (`prepare_and_align`, `inference`, measurement, export) |
| How much memory is needed? | Peak process RAM and GPU memory |
| How much does CUDA help? | CPU vs. CUDA timings on identical local inputs, with output agreement checked |
| How much storage is needed? | Disk usage for a standard set of table and image outputs |

Inputs and weights will be staged locally before timing starts so JSOC queue delays and network speed are excluded, and one-time model loading will be reported separately from repeated processing.

Note that durations in [1. Verification results](../VERIFICATION.md) include test setup and assertions and do not predict real-observation throughput.
