# Reading the results

The [matrix](../../tests/test-matrix.csv) indexes the sixteen core scenarios and two data center checks. It follows the final report, including later observations that qualified earlier results. Each row names the procedure, observation, outcome and repository-relative evidence path.

- **PASS** means the recorded test met its stated scope.
- **PARTIAL** means coverage was incomplete or results differed across sessions.
- **FAIL** means a measured result missed its target.

The offline suite checks files and behavior using fixtures. A green build does not turn partial lab results into passes.

## Results that need context

- **Gateway failover** — the VRRP role changed, but traffic to the virtual MAC failed to reach the routed path after DIST02 went offline. See [gateway evidence](../../tests/evidence/lan/gateway-failover.md).
- **Branch addressing** — earlier clients obtained leases through the HQ relay path. The [23 December capture](../../tests/evidence/services/T04_DHCP_branches_2026-12-23.txt) records the later failure. Tests using static addresses establish forwarding and ACL behavior only.
- **QoS** — reduced load eliminated measured priority voice loss, but delay remained above the target. See [trial notes](../../tests/evidence/qos/measurements.md).
- **Fabric recovery** — losing a spine interrupted traffic for about eight seconds against a five-second target. The campus learned tenant routes, while the leaf lacked a return default.

Console transcripts retain original device output and historical labels. Two private management addresses were replaced with documentation addresses 192.0.2.240 and 192.0.2.241. The [report](../report-latex/main.pdf) includes the measurements and methodology.
