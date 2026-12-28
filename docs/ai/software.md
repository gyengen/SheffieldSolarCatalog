# 1. Scientific software in the AI era

## The changing value of code

Artificial intelligence is making the implementation of algorithms, generation of source code and construction of computational workflows increasingly accessible and inexpensive.

Algorithm design, numerical implementation and software architecture remain skilled and valuable work. As routine code generation becomes less expensive, however, generating a working program is not equivalent to establishing its scientific validity. The effort required to establish confidence in scientific results remains substantial.

The value of scientific software increasingly resides in:

- Critically evaluated methods and explicit scientific assumptions.
- Tests that examine physical meaning as well as software execution.
- Documented units, coordinate conventions and measurement definitions.
- Reproducible results and traceable observational provenance.
- Transparent limitations, independent comparisons and accumulated domain expertise.

These qualities require scientific judgement, evidence and maintenance, even when an AI system can rapidly generate an alternative implementation.

AI-assisted contributions should demonstrate scientific or technical value proportional to the effort required to evaluate and maintain them. Avoid unnecessary complexity, redundant functionality and excessive documentation. Generating more material does not justify transferring the burden of critical evaluation to maintainers.

## Reuse and improve established software

SSC encourages AI-assisted development, but discourages unnecessary reinvention of established scientific methods. Before writing an implementation, investigate the relevant literature and existing research software. Prefer a suitable, evaluated implementation when available, and justify and verify alternatives when needed.

This is not an argument against innovation. It is an argument for directing effort towards new scientific questions, meaningful improvements and stronger evaluation rather than repeatedly recreating unverified versions of existing algorithms.

SSC should be evaluated by the same standards as other research software. Its current verification evidence is published in the [Verification](../verification/index.md) section, and its caveats and upstream data issues are documented in [Known issues](../issues/index.md).

[Next: 2. FAIR and reproducible research](fair.md)
