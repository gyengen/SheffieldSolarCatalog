# Performance

**Benchmarking is planned.** SSC currently records timings for individual runs. The previous benchmark runner has been retired. There is no standard performance score or supported benchmark command in this release.

## What we plan to measure

The proposed comparison uses the [1 July 2023 SDO/HMI reference observation](science/measurements.md#reference-observation). It contains a 4096 × 4096 continuum image, a line-of-sight magnetogram and 17 HARP bitmaps, including ten numbered patches. Keeping these files and the processing settings fixed lets researchers compare computers on the same task.

| Question | Planned measurement |
| --- | --- |
| How long does processing take? | Elapsed time and a breakdown by processing stage |
| How much memory is needed? | Peak process RAM and, where available, GPU memory |
| How much does CUDA help? | CPU and CUDA timings on identical inputs, with output agreement checked |
| How much storage is needed? | Bytes written for an agreed set of catalogue and image products |

Inputs and model weights would be available locally before timing starts. JSOC queue delays and transfer speeds depend on the service and network. Model loading and first-run overhead would be reported separately from repeated processing.

## Planning work today

The number and size of regions, spot complexity, optional field modelling and image exports can all change the cost. For a long study, time a small sample representative of your intended observations and output formats. Use that measured rate in [a processing plan](REPRODUCIBILITY.md#2-replay-a-run-or-save-a-portable-recipe). Treat the estimate as approximate.

The [verification report](../VERIFICATION.md) describes the checks performed on SSC. Its test durations include setup and checks and cannot predict the time required for a real observation.
