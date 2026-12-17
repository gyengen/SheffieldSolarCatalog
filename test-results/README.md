# SSC 0.2.0.dev13 verification records

See the [verification report](../VERIFICATION.md) for what the checks establish and the [case index](cases.md) for individual outcomes.

| Installed wheel | Passed | Failed | Blocked | Skipped | JUnit |
|---|---:|---:|---:|---:|---|
| Offline | 149 | 0 | 0 | 15 | [Offline results](suites-offline.xml) |
| Local HMI files | 155 | 0 | 0 | 9 | [Local HMI results](suites-hmi.xml) |

The [combined JSON](verification.json) records the two runs under the keys `offline` and `hmi`. Each includes the original per-case outcomes, measured values where available, individual timings, environment and input hashes. Neither mode requests a live export. See [separate acquisition checks](verification.md) for the network result.

[Reproduce these runs](../TESTING.md) · [Previous releases](archive/) · [dev12 comparison](archive/dev12/overview.md)
