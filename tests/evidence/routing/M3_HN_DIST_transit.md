# Hanoi DIST pair — initial OSPF attempt

Both Gi0/2 interfaces reported up/up. CDP on DIST01 showed DIST02 Gi0/2 on local Gi0/2. Both IPv4 and IPv6 OSPF neighbor tables were empty on both switches. Neither remote loopback was present in the corresponding routing table. All four loopback-sourced ping tests returned 0/5. The operator had not saved the attempted configuration. Direct transit reachability, effective OSPF settings and root cause await verification.

DIST01 Gi0/2 was a routed port with 10.20.0.33/30 and 2001:db8:20:f001::1/64, configured for OSPFv2 and OSPFv3 process 20, area 0, point-to-point. From DIST01 the IPv4 transit ping to 10.20.0.34 received 4/5 replies (2/3/6 ms), and IPv6 to 2001:db8:20:f001::2 received 5/5 (1/2/7 ms). Effective Hello/passive status on both switches remains to be checked.

Both switches explicitly reported "No Hellos (Passive interface)" and zero adjacent neighbors on Gi0/2 for both OSPFv2 and OSPFv3. Both ends agreed on area 0, process 20, point-to-point network type and Hello/Dead intervals of 10/40 seconds. Passive operation on the transit link prevented neighbor discovery. Recovery has not yet been tested.

After the Gi0/2 passive-interface correction, DIST01 reported neighbor 10.20.0.2 FULL on Gi0/2 in both OSPFv2 (peer address 10.20.0.34) and OSPFv3 (process 20, local router ID 10.20.0.1). This verifies adjacency recovery as observed from DIST01. Reciprocal neighbor output, learned loopback routes, loopback-sourced ping results and startup-save acknowledgements are still pending.

The operator confirmed all four requested loopback-sourced IPv4/IPv6 pings reached 5/5 in both directions and both startup saves returned [OK]. These results are operator-reported; individual ping, route lookup, DIST02 neighbor and save transcripts were not supplied in this update. The DIST01 dual-stack FULL tables were supplied directly. This closes the tested DIST-pair reachability and save checkpoint; EDGE route learning and client forwarding at Hanoi still require tests.

## Hanoi EDGE01 direct-link checks

Both routed interfaces were up/up. CDP confirmed the remote ports below. RTT values are min/avg/max in milliseconds.

| EDGE01 port and peer | IPv4 source to target | IPv4 replies and RTT | IPv6 source to target | IPv6 replies and RTT |
|---|---|---|---|---|
| Gi0/1 to DIST01 Gi1/1 | 10.20.0.38 to 10.20.0.37 | 4/5 (1/1/2), repeat 5/5 (1/1/3) | 2001:db8:20:f002::2 to 2001:db8:20:f002::1 | 5/5 (1/2/5) |
| Gi0/2 to DIST02 Gi1/1 | 10.20.0.42 to 10.20.0.41 | 4/5 (1/1/2), repeat 5/5 (1/1/2) | 2001:db8:20:f003::2 to 2001:db8:20:f003::1 | 5/5 (1/3/8) |

PASS for direct IPv4/IPv6 connectivity on both EDGE01 campus links. EDGE adjacencies and learned routes await verification.

## EDGE01 OSPF neighbor and route verification

EDGE01 reported both 10.20.0.1 on Gi0/1 and 10.20.0.2 on Gi0/2 FULL in OSPFv2 and OSPFv3. Its IPv4 and IPv6 route listings each contained 13 intra-area prefixes: ten campus VLANs (10, 20, 30, 40, 50, 60, 99, 150, 151, 152), the DIST transit network and two DIST loopbacks. All ten VLAN prefixes in each family matched design/addressing/ip-plan.csv. The filtered listings establish prefix learning; they omit continuation lines for next hops. PASS for EDGE01 campus adjacency and route learning. EDGE01 loopback-sourced probes and startup saves after the EDGE changes await evidence.

## EDGE01 loopback to campus SVIs

The IPv4 probes used source 10.20.0.3 and the IPv6 probes used source 2001:db8:20:ffff::3. RTT values are min/avg/max in milliseconds.

| Target | First run | Repeat |
|---|---|---|
| DIST01 VLAN 99, 10.20.1.2 | .!!!! 4/5 (2/2/3) | 5/5 (2/3/4) |
| DIST01 VLAN 99, 2001:db8:20:99::2 | .!!!! 4/5 (1/2/3) | 5/5 (1/2/3) |
| DIST02 VLAN 10, 10.20.14.3 | .!!!! 4/5 (6/7/8) | 5/5 (4/10/31) |
| DIST02 VLAN 10, 2001:db8:20:10::3 | !.!!! 4/5 (1/2/3) | 5/5 (1/1/2) |

PASS for IPv4/IPv6 reachability from EDGE01 Loopback0 to these two SVIs. The operator confirmed successful startup saves on HN-EDGE01, HN-DIST01 and HN-DIST02 after the EDGE changes. VLAN 10 client-to-EDGE01 forwarding still awaits verification.

## Hanoi VLAN 10 client to EDGE01 Loopback0

PC10 reported 10.20.14.11/25 with gateway 10.20.14.1 and 2001:db8:20:10::11/64. The VPCS ROUTER LINK-LAYER field was empty before the probes. All five IPv4 probes to 10.20.0.3 received replies (TTL 254). IPv6 probes to 2001:db8:20:ffff::3 timed out on sequences 1 and 2, then received replies on sequences 3 through 5 (TTL 63). IPv6 reachability was observed; the cause of the two initial timeouts is unconfirmed. On recheck the router link-layer address was 00:00:5e:00:02:0a. All five repeated IPv6 probes received replies (TTL 63, RTT 5.871–21.572 ms). PASS for dual-stack forwarding from Hanoi PC10 on VLAN 10 to EDGE01 Loopback0.
