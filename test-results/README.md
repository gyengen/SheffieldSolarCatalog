# SSC 0.2.0.dev11 test results

The [verification overview](../VERIFICATION.md) explains the five objectives and the [full report](verification.md) describes the observations, software and reproduction steps.

| Installed-wheel run | Passed | Skipped | Failed | Original JUnit |
|---|---:|---:|---:|---|
| Bundled reference data | 133 | 6 | 0 | [Offline](suites-offline.xml) |
| Full-resolution HMI data | 136 | 3 | 0 | [HMI](suites-hmi.xml) |

The [case index](cases.md) pairs readable pytest names with recorded outcomes. In [verification.json](verification.json), `original` is the dev10 ID, `nodeid` matches the dev11 JUnit records and `current_nodeid` selects the case in the current suite. The input hashes and measured outcomes are unchanged.

[Earlier releases](archive/) · [Testing guide](../TESTING.md)
