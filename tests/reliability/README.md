# Reproducibility and operational reliability

Can a run be verified, resumed and replayed without silently changing its inputs or results?

## Method

[Configuration and reporting checks](test_user_verification.py) use isolated preference files, missing inputs and controlled failures to verify precedence, privacy and status reporting. The HTML, JSON and JUnit comparison checks escaped text and reported measurements. Each suite must define acceptance criteria for all its cases. No live service or personal configuration is required.

The same module checks rejection of incomplete cache updates and changed files. A small FITS unit fixture distinguishes header comments from changes to pointing or pixels. The interruption check requires every missing result to appear in the report.

Interrupt processing, simulate partial transfers, corrupt stored labels and substitute an incorrect model digest. Check that SSC detects failures, preserves committed results and repairs recoverable products. Verify coverage, provenance and replay using controlled inputs.

## Reference and acceptance criteria

Use controlled inputs, expected digests and recorded run manifests. A mismatch must be reported, and a resumed run must preserve verified work. Coverage, provenance and replay checks compare output keys and settings to their expected values.

## Limits

Simulated transfers and interruptions cover specific failure paths. They cannot guarantee live JSOC availability, uninterrupted execution or recovery from every storage failure.

## Run this category

Run from the repository root with `python -m pytest tests/reliability -v -ra`.

- [Model integrity and coverage](test_model_integrity_and_coverage.py)
- [Provenance and replay](test_provenance_and_replay.py)
- [Streaming and recovery](test_streaming_and_recovery.py)

[All objectives](../README.md) · [Test requirements](../../TESTING.md)
