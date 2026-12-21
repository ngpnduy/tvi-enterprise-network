# Member 4 WAN QoS measurement

Dedicated probes in `TVI-Final-Integrated`; Ubuntu 24.04, 1 vCPU and 512 MiB each. Base image and private cloud-init seeds are host assets, not Git files.

| Probe | Access connection | IPv4 | Gateway |
|---|---|---|---|
| TVI-HQ-QOS01 | HQ-ACC02 Gi3/0, VLAN 60 | 10.10.8.5/21 | 10.10.8.1 |
| TVI-HN-QOS01 | HN-ACC02 Gi2/1, VLAN 60 | 10.20.4.5/22 | 10.20.4.1 |

The `.5` addresses use the D10 static reservation, outside the DHCP pool. These are synthetic traffic probes, not additional production service nodes. Keep PHONE60's existing connections.

Use `qos-test-port-hq.cfg` for HQ and `qos-test-port.cfg` for HN. HQ Gi2/0–Gi2/3 carry Member 3's DC management connections; preserve them. Keep the original unused-port configuration in the private pre-change backup. Only enable the explicitly connected test ports.

## T10 sequence

Use the existing [traffic generator](../../tools/tvi_traffic.py), [comparison utility](../../tools/compare_qos.py), and [T10 acceptance procedure](../../../tests/procedures/N4_services_security_qos_tests.md#t10).

1. Use a controlled module: ISP-A, HQ/HN EDGE01, one DIST per site, ACC02 at each site and the two probes. This is an IPv4 QoS experiment, not an IPv6 FHRP test. Keep other sites/DC stopped after saving and confirming no active users. If HQ-ACC01 is stopped, MGMT-CLOUD device SSH is unavailable; GNS3/Tailscale console access remains independent.
2. Confirm the real HQ–HN IPsec path and probe connectivity. Apply input marking and the intended LLQ shaper from the N4 generator to both edges.
3. Start `python3 tvi_traffic.py recv` on HQ-QOS01 and preserve its JSON output.
4. From HN-QOS01 run A: `python3 tvi_traffic.py send 10.10.8.5 --seconds 30 --no-bulk` with `TVI-WAN-SHAPE` on HN-EDGE01 Gi0/0.
5. Run B with `TVI-WAN-SHAPE-FIFO`: `python3 tvi_traffic.py send 10.10.8.5 --seconds 30`.
6. Restore `TVI-WAN-SHAPE` and repeat the same loaded command for C. Always restore LLQ if the experiment aborts.
7. Capture `show policy-map interface GigabitEthernet0/0`, input marking counters on Gi0/1 and Gi0/2, and IPsec replay/error counters before/after runs. Compare counter deltas; do not attribute lifetime totals to one run.
8. Summarize the three receiver runs with `python3 lab/tools/compare_qos.py receiver.jsonl`. Confirm EF/AF31 classification, controlled congestion and improved voice loss/delay against FIFO. Save the intended policy only after verification.

Kea/DNS are unnecessary once these statically addressed probes are prepared. The 2 Mbps bottleneck is artificial and proves no production throughput or SLA. [The first actual A/B/C run on 21 December](../../../tests/evidence/qos/T10_2026-12-21.md) captured EF/AF31 and congestion but failed acceptance because the unloaded baseline already lost packets. Repeat after investigating the simulated forwarding path; do not claim PASS from configuration counters alone.
