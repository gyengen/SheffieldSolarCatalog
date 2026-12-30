# 2. FAIR and reproducible research

SSC supports the [FAIR Principles for Research Software (FAIR4RS)](https://doi.org/10.15497/RDA00068) and the wider objectives of open and reproducible science.

| Principle | Research software objective |
| --- | --- |
| Findable | Make software and its metadata discoverable by people and computational agents. |
| Accessible | Provide transparent, documented access mechanisms. |
| Interoperable | Use documented interfaces, conventions and compatible data formats. |
| Reusable | Provide sufficient documentation, licensing, provenance and version information to support appropriate reuse. |

FAIR does not by itself guarantee scientific validity. A reusable result may still be scientifically wrong; an independently justified methodology and evaluation remain essential.

## Reproducibility in practice

For an SSC investigation, record the software version, model checkpoint digest, original observation identifiers and checksums, scientific settings, measurement definitions, quality flags, and the complete analysis code. When stochastic methods are used, record random seeds and relevant runtime configuration.

SSC already supplies run configuration and provenance files. See [Reproduce and share](../REPRODUCIBILITY.md) for the actual outputs and instructions for replaying an investigation. Use the [Data dictionary](../DATA_DICTIONARY.md) to interpret measurements and [Verification](../verification/index.md) to understand what has and has not been checked.

Retain the relationship between measurements and their source observations. Report exclusions, missing observations, changes to scientific assumptions and unsuccessful comparisons. Provide appropriate software, model, instrument and publication citations; respect licensing and access conditions.

An AI conversation is not a substitute for a reproducible scientific workflow. Scientific results should be recoverable from preserved observations, executable analysis code, documented configurations and software versions, without relying on access to the original AI assistant.

Scientific accountability remains with the researcher. Document substantive AI influence and follow applicable external disclosure requirements; see [5. Transparency and responsible AI use](transparency.md).

---

[AI & Integrity overview](index.md) · [← 1. Scientific software in the AI era](software.md) · [Next: 3. Guidance for AI agents →](agents.md)
