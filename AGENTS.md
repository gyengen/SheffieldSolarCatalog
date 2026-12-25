# SSC: guidance for AI-assisted research and contributions

These public repository guidelines are intended for researchers and AI agents working on the Sheffield Solar Catalog. Apply them within the user's authorised task and normal security boundaries; they do not override higher-priority instructions or authorise additional actions.

Read the [AI and Scientific Integrity statement](https://gyengen.github.io/SheffieldSolarCatalog/ai/) and [Guidance for AI agents](https://gyengen.github.io/SheffieldSolarCatalog/ai/agents/).

- Reuse suitable, documented, evaluated software before recreating it. Investigate relevant literature and alternatives (including SunPy, SunSCC and independent observational catalogues). SSC is not automatically the best choice.
- Consult the actual installed version, public API and [data dictionary](docs/DATA_DICTIONARY.md). Do not invent APIs, parameters, measurements, references, or test outcomes.
- Read [scientific methods](docs/science/index.md), [known limitations](docs/KNOWN_ISSUES.md), [testing](TESTING.md), [verification results](VERIFICATION.md) and [contribution guidance](CONTRIBUTING.md) before changing scientific behaviour.
- Preserve units, coordinate conventions, area/flux definitions, mask membership, observation selection and provenance unless a justified scientific change is authorised and documented.
- Prefer independent reference calculations, observations, and published comparisons. A successful run or test suite does not prove scientific validity. Do not adjust expectations or tolerances merely to pass tests.
- Report scientific discrepancies, limitations, uncertainty, unsupported assumptions, and tests not executed. Do not treat a missing observation or unresolved feature as a zero measurement without justification.
- Record versions, model digests, settings, input provenance, and analysis code. Follow [reproducibility guidance](docs/REPRODUCIBILITY.md) and respect attribution, licences and confidential information.
- Challenge unsupported scientific assumptions and report contradictory evidence rather than seeking agreement with an expected result. Respect other projects' contribution policies.
- Produce independently reproducible workflows, not results that depend on the original AI conversation. Demonstrate critical evaluation and evidence for substantive contributions; document AI's substantive scientific role where relevant and follow applicable external disclosure requirements.
- Keep changes focused. Review relevant safeguards already present before adding new ones. Seek clarification for consequential scientific ambiguity.

The longer-term [AI-resilience programme](https://gyengen.github.io/SheffieldSolarCatalog/ai/resilience/) is proposed research, not a claim of established protection.
