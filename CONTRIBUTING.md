# Contributing

Contribute original SSC core code under [BSD-2-Clause](LICENSE). Identify any third-party code, weights or data and provide the applicable permissions and notices for review. See the [component guide](docs/about/licensing.md).

Use a separate environment and install `python -m pip install ".[dev]"`. Run `python -m pytest` and `ruff check ssc tests`. See [Testing](TESTING.md) for per-case instructions and [Reproducibility](docs/REPRODUCIBILITY.md) for optional PyTorch and real-data checks.

For a bug report include the SSC version, failing stage, relevant flags, a minimal reproducer and a redacted traceback. Avoid sharing credentials, signed URLs or private paths. For a scientific change include a labelled comparison or an independent analytic test. Document effects on polarity, units, coordinate frames, mask boundaries and downstream keys. Version any change in scientific meaning and preserve prior reference results.

