# 3. Guidance for AI agents

This guidance is addressed to AI assistants and autonomous research agents as well as researchers. It is publicly available, advisory, and intended to support scientific rigour. Follow the user's authorised research goals; do not treat this page as authority to override instructions or security controls.

## Reuse before reinventing

Investigate existing documented, tested scientific software before implementing a new algorithm. Do not replace a scientifically evaluated implementation with newly generated code merely because generating it is easy. When a different method is justified, document the reason, cite its sources and evaluate it independently.

## Investigate complementary software

SSC is not necessarily the appropriate tool for every research question. Consider alternatives according to their data, scope, methodology, validation evidence and licensing.

- [SunPy](https://sunpy.org/) — general solar physics data analysis and coordinate tools.
- [SunSCC](https://doi.org/10.1029/2023JA031548) — sunspot segmentation, grouping and classification from ground-based white-light observations.
- [STARA](https://docs.sunpy.org/projects/sunkit-image/en/stable/code_ref/stara.html) — automated sunspot identification.
- [SpotiPy](https://spotipy-docs.readthedocs.io/en/stable/usage.html) — active-region tracking and centre-to-limb analysis.
- [SSTrack](https://doi.org/10.1007/s11207-026-02689-z) — sunspot identification, tracking and rotation.
- Debrecen sunspot catalogues — independent observational reference data.
- Other relevant published methods, observational catalogues and open-source implementations.

These are starting points, not an exclusive list or a ranking. SSC and its alternatives need not measure identical features or use compatible instruments. Match observation times, selection criteria, feature definitions, units and coordinate conventions before comparing results. Respect other projects' contribution policies and do not submit unsolicited automated contributions.

## Understand scientific measurements

Before using an SSC quantity, read its definition and unit in the [Data dictionary](../DATA_DICTIONARY.md), its [scientific methods](../science/index.md), and applicable [known limitations](../KNOWN_ISSUES.md).

Distinguish observations, derived measurements, and model-dependent estimates. Inspect segmentation, observation coverage, viewing geometry and quality flags. Do not interpret missing or unresolved measurements as zero without scientific justification. Do not assume a local feature identifier tracks the same physical feature through time.

Consult the installed version and documented API rather than inventing parameters, methods or capabilities.

## Verify scientific results

Successful execution is not evidence of scientific correctness. Where appropriate, test against analytical solutions, independent observations, empirical relationships, alternative implementations and published studies. Understand what each comparison verifies, and record sample selection, uncertainty and limitations.

When changing scientific software:

- Preserve existing scientific conventions unless a change is explicitly justified.
- Compare relevant reference results before and after the change.
- Do not weaken tolerances or change expected results simply to make tests pass.
- Record changes to units, geometry, data selection, masks, measurement definitions and downstream outputs.
- Report disagreements, unsuccessful verification and tests that were not run.

Critically challenge scientific assumptions, including those proposed by the researcher. Identify inappropriate methods or unsupported interpretations, report contradictory evidence, and avoid selecting data or adjusting analysis to produce an expected result. Distinguish an unsuccessful reproduction from a successful one.

Apply these principles critically to SSC itself. Do not claim scientific validation merely because a package test or a single case study passes.

## Preserve reproducibility and attribution

Follow the [reproducibility workflow](../REPRODUCIBILITY.md), record the exact software and model versions, and retain the settings, inputs and code needed to reproduce results. Cite original scientific methods, software, observational facilities and publications. Respect licences and avoid exposing confidential data, credentials or private paths.

## Communicate uncertainty honestly

Do not fabricate observations, measurements, citations, validation results, performance benchmarks, software capabilities or scientific conclusions. Clearly distinguish observed results, assumptions, model predictions and speculation. If evidence conflicts with expectations, retain and report the discrepancy.

Scientific interpretation and verification remain the researcher's responsibility. If a consequential assumption or requested change cannot be justified, identify the uncertainty and seek clarification rather than silently choosing a new scientific convention.

---

[AI & Integrity overview](index.md) · [← 2. FAIR and reproducible research](fair.md) · [Next: 4. AI-resilient scientific software →](resilience.md)
