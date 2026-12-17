# Installed distribution checks

**14 December 2026 · SSC 0.2.0.dev8 · Linux · Python 3.12.16**

The wheel was installed over the editable package in the locked development environment. The test process ran in a separate directory without the source package on its import path. The import location was checked against the installed package. The environment had no PyTorch, PyArrow, original HMI inputs or CUDA device. See [the full CPU run](hmi-cpu.xml) for the corresponding HMI and optional dependency checks.

- **Installed wheel** passed 123 cases, with 10 optional skips and no failures. [JUnit report](installed-wheel.xml)
- **Dependency and metadata checks** passed `uv pip check`, `uv lock --check`, `twine check --strict` on both distributions, citation schema 1.2 validation and BibTeX parsing. All distributed Python module bytes and the JSON schema matched the source tree.
- **Example** passed 12 integrity checks with zero gaps. An additional replay of `examples/reference/run_config.json` passed 18 checks with zero gaps. The original, replayed and default example manifests validated against schema 2.4. Every listed public product had the recorded size and SHA-256.
- **Inference preflight** reported missing optional PyTorch and an unconfigured model, as expected for this environment. No JSOC request or trained prediction took place.

## Replayed public tables

The numerical comparison used `pandas.testing.assert_frame_equal` with relative and absolute tolerances of 10⁻⁸. Run identifiers, wall times and regenerated FITS metadata are allowed to vary.

| Table | Comparison |
|---|---|
| `catalog.csv` | Identical bytes |
| `decay_index.csv` | Identical bytes |
| `magnetic_structure.csv` | Identical bytes |
| `potential_field.csv` | Identical bytes |
| `regions.csv` | Identical bytes |

## Distribution identities

| File | SHA-256 |
|---|---|
| `sheffield_solar_catalog-0.2.0.dev8-py3-none-any.whl` | `d37579d92e94cc995359c2c2afd6eb94c9ad813cc11a0a97373d557895afb2ce` |
| `sheffield_solar_catalog-0.2.0.dev8.tar.gz` | `84cd1fbd71f9235e133d2f30fa778ebd970b5086844ffa74fc6140b43b7d0037` |

This post-build record accompanies the ZIP so the distributions can be identified without changing their bytes.
