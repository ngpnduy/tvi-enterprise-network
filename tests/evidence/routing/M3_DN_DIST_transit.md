
## Da Nang DIST pair preflight

The operator reported connecting the Gi0/2 cable. On both switches IOS showed Gi0/2 administratively disabled in VLAN 1 with a description naming the opposite DIST. Po1(SU) used LACP with Gi0/0(P) and Gi0/1(P) on both ends. The Gi0/2 peer identity, routed connectivity and OSPF adjacency still require live verification.

DIST01 reported Gi0/2 up/up, with CDP confirming DIST02 Gi0/2 as its peer. The IPv4 transit probe from 10.30.0.33 to 10.30.0.34 received 5/5 replies (RTT 1/1/3 ms); the IPv6 transit probe from 2001:db8:30:f001::1 to 2001:db8:30:f001::2 received 5/5 (RTT 1/2/7 ms). DIST01 showed OSPFv2 neighbor 10.30.0.2 FULL on Gi0/2. The transcript ended at the IPv6 neighbor command; its result, remote loopback learning and reachability, and startup saves are unverified.

DIST01 had no IPv6 OSPF neighbor. Both switches reported "No Hellos (Passive interface)" and zero adjacent neighbors on Gi0/2 under OSPFv3 process 30, area 0, instance 0. Both had matching point-to-point type and 10/40 second Hello/Dead timers. OSPFv3 recovery is pending.

After applying the Gi0/2 OSPFv3 passive-interface exception, DIST01 reported neighbor 10.30.0.2 FULL and DIST02 reported neighbor 10.30.0.1 FULL, both under process 30 on Gi0/2. This confirms OSPFv3 adjacency recovery on both ends. Loopback route lookups, bidirectional loopback-sourced pings and startup saves are pending.

## DIST pair verification after OSPFv3 recovery

DIST02 also showed its OSPFv2 neighbor FULL. Both switches learned the opposite Loopback0 through OSPF process 30 on Gi0/2. IPv4 routes had distance 110 and metric 2, IPv6 routes had distance 110 and metric 1. All routes were intra-area.

| Direction | Remote IPv4 loopback / next hop | IPv4 replies (RTT min/avg/max, ms) | Remote IPv6 loopback / next hop | IPv6 replies (RTT min/avg/max, ms) |
|---|---|---|---|---|
| DIST01 to DIST02 | 10.30.0.2/32 via 10.30.0.34 | 5/5 (1/1/2) | 2001:db8:30:ffff::2/128 via fe80::eec:55ff:fe6c:2 | 5/5 (1/1/1) |
| DIST02 to DIST01 | 10.30.0.1/32 via 10.30.0.33 | 5/5 (1/2/3) | 2001:db8:30:ffff::1/128 via fe80::ef8:a4ff:fe7e:2 | 5/5 (1/1/2) |

All probes used the local loopback as source. The operator confirmed successful startup saves on both switches. PASS for dual-stack routing between the Da Nang DIST pair. EDGE and client forwarding still require live verification.

## EDGE01 direct campus links

EDGE01 Gi0/1 (10.30.0.38) and Gi0/2 (10.30.0.42) were up/up. Two CDP captures identified DIST01 Gi1/1 and DIST02 Gi1/1 respectively. Probes used the local EDGE01 transit address for each family.

| Peer | IPv4 replies, RTT min/avg/max (ms) | IPv6 replies, RTT min/avg/max (ms) |
|---|---|---|
| DIST01 Gi1/1, 10.30.0.37 and 2001:db8:30:f002::1 | 4/5 (2/2/3), repeat 5/5 (1/1/2) | 5/5 (1/2/6) |
| DIST02 Gi1/1, 10.30.0.41 and 2001:db8:30:f003::1 | 4/5 (1/2/3), repeat 5/5 (1/1/3) | 5/5 (1/2/6) |

PASS for direct dual-stack connectivity on both EDGE01 links. EDGE OSPF neighbors and learned campus routes await verification.

## EDGE01 campus OSPF neighbors and learned routes

EDGE01 saw both DIST01 (10.30.0.1 on Gi0/1) and DIST02 (10.30.0.2 on Gi0/2) FULL in OSPFv2 and OSPFv3. The IPv4 neighbor addresses were 10.30.0.37 and 10.30.0.41 respectively. Each address family had 13 intra-area routes: two DIST loopbacks, the inter-DIST transit prefix and all ten expected campus VLAN prefixes. VLANs 10, 20, 30, 40, 50, 60, 99, 150, 151 and 152 matched design/addressing/ip-plan.csv in both families. PASS for neighbor formation and prefix learning on EDGE01. Loopback-sourced SVI reachability, post-change startup saves and PC10 forwarding await live verification.

## EDGE01 loopback to campus SVIs

Probes used EDGE01 Loopback0 (10.30.0.3 and 2001:db8:30:ffff::3). RTT values are min/avg/max in milliseconds.

| Target | First run | Repeat |
|---|---|---|
| DIST01 VLAN 99, 10.30.1.2 | .!!!! 4/5 (2/2/3) | 5/5 (2/2/3) |
| DIST01 VLAN 99, 2001:db8:30:99::2 | .!!!! 4/5 (2/3/4) | 5/5 (1/1/3) |
| DIST02 VLAN 10, 10.30.15.3 | 5/5 (2/2/5) | Not needed |
| DIST02 VLAN 10, 2001:db8:30:10::3 | !.!!! 4/5 (1/2/6) | 5/5 (2/2/3) |

PASS for routed IPv4/IPv6 reachability from EDGE01 Loopback0 to both tested SVIs. The operator confirmed successful post-change startup saves on DN-EDGE01, DN-DIST01 and DN-DIST02. VLAN 10 client-to-EDGE01 forwarding awaits verification.

## VLAN 10 client to EDGE01 Loopback0

TVI-DN-PC10 reported 10.30.15.11/25 with gateway 10.30.15.1 and 2001:db8:30:10::11/64. ROUTER LINK-LAYER was empty in the pre-test output. All five IPv4 probes to 10.30.0.3 received replies (TTL 254). The first valid IPv6 ping to 2001:db8:30:ffff::3 received replies on sequences 3–5 (3/5); the repeat received replies on all five sequences (TTL 63, RTT 5.918–7.418 ms). No post-probe router link-layer reading was supplied.

PASS for dual-stack forwarding from Da Nang VLAN 10 PC10 to its local EDGE01 loopback. The corresponding HQ and Hanoi checks are recorded in M3_HQ_DIST_transit.md and M3_HN_DIST_transit.md. These checks cover three local campus paths. Cross-site WAN forwarding and HQ service applications require separate results.
