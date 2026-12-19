# SSC 0.2.0.dev14 verification records

See the [verification report](../VERIFICATION.md) for what the checks establish and the [case index](cases.md) for individual outcomes.

| Installed wheel | Passed | Failed | Blocked | Skipped | JUnit |
|---|---:|---:|---:|---:|---|
| Offline | 149 | 0 | 0 | 15 | [Offline results](suites-offline.xml) |
| Local HMI and U-Net | 156 | 0 | 0 | 8 | [Local HMI results](suites-hmi.xml) |

The [combined JSON](verification.json) records the two runs under the keys `offline` and `hmi`. Each includes the original per-case outcomes, measured values where available, individual timings, environment and input hashes. Neither mode requests a live export. See [separate acquisition checks](verification.md) for details of the earlier JSOC export.

[Reproduce these runs](../TESTING.md) · [Previous releases](https://github.com/gyengen/SheffieldSolarCatalog/tree/ec0307afe2e93eb0370914c344f6f221621c9867/test-results/archive/) · [dev13 comparison](https://github.com/gyengen/SheffieldSolarCatalog/blob/ec0307afe2e93eb0370914c344f6f221621c9867/test-results/archive/dev13/overview.md)
