# 4. AI-resilient scientific software

**Proposed research and development programme.** SSC's longer-term ambition is to investigate whether scientific software can be made more resilient to AI-assisted changes that silently alter the meaning of scientific results. This is not a claim that the architecture already provides such a guarantee.

The threat is a plausible software change that passes conventional tests while changing a physical measurement, unit, coordinate convention, feature membership or observation selection. Such failures can arise from human or AI-authored code.

Our research question is: **which safeguards best detect scientifically wrong changes, and at what maintenance cost?**

## Proposed investigation

| Phase | Objective |
| --- | --- |
| 1. Define the threat | Specify realistic scientific faults and the consequences of undetected changes. |
| 2. Define scientific invariants | Select a small set of quantities, such as corrected area, magnetic flux and umbra–spot membership, with independently justified expectations and tolerances. |
| 3. Evaluate existing safeguards | Deliberately introduce realistic faults in an isolated test environment and record detections, misses and false alarms. |
| 4. Close demonstrated gaps | Add only necessary safeguards. Re-run the same faults and additional held-out faults; compare detection and maintenance costs. |
| 5. Investigate generalisability | Evaluate the approach in a second scientific package before making wider architectural claims. |

## Scope and exit criteria

SSC already provides numerical verification, reproducible configurations, recorded scientific conventions and provenance. The programme starts by auditing these existing capabilities against **all five phases**, rather than assuming new components are required.

The initial phase covers the audit, independently justified reference measurements and a baseline fault-detection experiment. Moving to additional safeguards requires recording:

- Coverage of all five phases, existing capabilities, identified gaps and evidence.
- The selected invariants, their sources, tolerances and known limitations.
- A reproducible set of fault cases, detections, misses and false alarms.
- A justified proposal for each additional safeguard and how its benefit and maintenance cost will be assessed.

Further implementation and generalisation depend on reviewing that evidence. Faults used to develop a safeguard are separated from held-out faults used to assess it, and unexpected results are recorded rather than presenting an untested approach as successful. Any novelty claims will be checked against prior work on scientific software testing, mutation testing and metamorphic testing.

Existing checks and their scope are documented in [Verification](../verification/index.md); scientific limitations are described in [Known limitations](../KNOWN_ISSUES.md). This research programme extends that foundation rather than duplicating it.

---

[AI & Integrity overview](index.md) · [← 3. Guidance for AI agents](agents.md) · [Next: 5. Transparency and responsible AI use →](transparency.md)
