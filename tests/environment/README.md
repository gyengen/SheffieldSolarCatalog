# Installation and computational environment

Run `ssc self-test --suite environment` to check your effective settings without contacting JSOC. Developers can run `python -m pytest tests/environment -ra`. All six checks share [one module](test_environment.py).

SSC verifies a CPU sum against its analytic value and creates temporary files in the closest existing directories for working, input and output paths. The PyTorch probes check a known tensor result and execute on the requested device. An unavailable explicit GPU fails the device check. When CUDA is selected and available, SSC records free and total GPU memory and requires an exact match for a small double-precision matrix product with integer entries.

A cached U-Net file must match the approved SHA-256. An explicitly configured missing checkpoint fails. Absent optional resources otherwise produce skips. Weights are never downloaded by verification. When the digest matches and PyTorch is available, SSC loads the state dictionary with the production loader and passes a 64 × 64 intensity ramp through the model on the selected device. The result must preserve the shape, remain finite and lie in [0, 1]. The report separates file integrity and inference. Without PyTorch, only the digest is checked. These probes cannot predict memory use for a full observation, future disk quotas or detection accuracy.

[All suites](../README.md)
