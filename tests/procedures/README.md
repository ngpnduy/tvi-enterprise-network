# Measurement protocol

Read the procedure and observation columns of the [matrix](../test-matrix.csv) together. Use an isolated topology for disruptive scenarios.

1. Record the device versions, node set, baseline routes, timer values and relevant counters. Use one time source.
2. Establish positive and negative controls. For ACLs, confirm the intended permit or deny counter changes. A timeout alone is inconclusive.
3. Introduce one failure at a time. Record consecutive missed replies, elapsed time and the new next hop. Test IPv4 and IPv6 independently.
4. Restore the original link or process and confirm the preferred path returns. Keep failure and restoration measurements separate.
5. Preserve the raw output privately and publish only reviewed, sanitized evidence.
