# Campus switching and gateway availability

Each site uses two distribution switches and two access switches. Rapid PVST+ keeps one uplink per access switch in reserve. DIST01 has bridge priority 24576 and DIST02 has 28672. Keeping the preferred gateway on the root bridge reduces the number of links a frame normally crosses. Two links form the LACP trunk Po1 between the distribution switches. A separate routed link on Gi0/2 carries OSPF. Access ports carry one VLAN. The trunks use an explicit VLAN list and native VLAN 999.

## Evidence for the 5 December milestone

| Site | User and infrastructure VLANs | PC10 to PC20 and PC30 | Loss during primary distribution isolation | Saved configurations |
|---|---:|---|---|---|
| [HQ](../../tests/evidence/lan/hq/B1_failover_ping.txt) | 9 | [IPv4](../../tests/evidence/lan/hq/ping_PC10.txt) and [IPv6](../../tests/evidence/lan/hq/ping6_PC10.txt) reachable | 6 of 90 | [HQ](../../tests/evidence/lan/hq/write_memory.txt) |
| [Hanoi](../../tests/evidence/lan/hanoi/B1_failover_ping.txt) | 10 | [IPv4](../../tests/evidence/lan/hanoi/ping_PC10.txt) and [IPv6](../../tests/evidence/lan/hanoi/ping_PC10.txt) reachable | 5 of 90 | [Hanoi](../../tests/evidence/lan/hanoi/write_memory.txt) |
| [Da Nang](../../tests/evidence/lan/danang/B1_failover_ping.txt) | 10 | [IPv4](../../tests/evidence/lan/danang/ping_PC10.txt) and [IPv6](../../tests/evidence/lan/danang/ping_PC10.txt) reachable | 6 of 90 | [Da Nang](../../tests/evidence/lan/danang/write_memory.txt) |

The team isolated DIST01 by shutting its access uplinks and Po1. DIST02 took over and traffic resumed. The counts above cover each complete IPv4 run. They do not measure exact outage duration. For a short demonstration, start a continuous inter-VLAN ping, record the gateway roles, isolate the primary, then show the backup forwarding while the primary is still isolated. Restore the links and verify both gateway roles and both Po1 members. The [routing tests](M3_campus_routing_EN.md) cover local loopbacks and EDGE01.

## Management and unused ports

The [12 December backups](../../tests/evidence/automation/Campus_backup_2026-12-12.md) show SSHv2 on all 12 switches. All 111 physical access ports assigned to VLAN 999 were administratively shut down (31 at HQ and 40 at each branch). Eight additional shutdown ports were reserved for EDGE02 or HQ leaf connections. This count covers configured port assignments. It cannot establish which ports had cables attached.

## Limits observed in subsequent tests

The access uplink test succeeded at all three sites. With only one end of Gi0/1 disabled on the distribution pair, VLAN 99 lost all ten probes at every site despite Po1 reporting up. The other switch kept its end of the cable up. LACP suspended the port, but packet captures in Hanoi showed that IOSvL2 still sent part of the traffic into it.

On 14 December we disconnected each Po1 cable in GNS3 for about two minutes, so both switches lost the link as they would with a cut cable. In every VLAN the two switches could still ping each other over the remaining cable. The continuous ping lost between 2 and 21 packets out of more than 21,000 per run, mostly while the cable was being reconnected. The longest gap was 16 packets at HQ, or about 16 seconds. For maintenance on this lab image, shut down both ends of the member link. See the [LACP results](../../tests/evidence/lan/T02_LACP_2026-12-14.md) and the [earlier branch tests](../../tests/evidence/lan/T02-T03_HN-DN_2026-12-05.md).

At HQ, HSRP used DIST01 as expected. IPv6 traceroutes from both workstations reached DIST02 first while DIST01 reported VRRP MASTER. With dynamic neighbor discovery, PC10 received 84 of 90 replies from PC20. Temporarily fixing the two neighbor mappings on DIST02 yielded 90 of 90. After removing both entries the result returned to 84 of 90. This isolates a dependency on neighbor resolution, but does not explain why the backup forwarded the traffic. The [HQ record](../../tests/evidence/lan/T02-T03_HQ_2026-12-05.md) includes the sequence numbers and counter readings. Normal dual-stack connectivity is demonstrated. Full resilience remains unverified.
