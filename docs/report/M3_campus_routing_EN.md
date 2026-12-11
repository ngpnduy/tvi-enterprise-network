# Dual-stack campus routing at HQ, Hanoi and Da Nang

The team used the existing access and distribution LANs in the N2-dev GNS3 project to verify forwarding from a VLAN 10 workstation to the local edge router at each site. Each campus used OSPF area 0. The three tests were run independently.

## Implementation and verification

1. Check cabling and port roles. On each distribution switch, inspect the interface configuration and EtherChannel summary. Gi0/0 and Gi0/1 were LACP members of Port-channel1. Connect the separate Gi0/2 ports on DIST01 and DIST02 for routed traffic.
2. Configure the DIST transit link. On both Gi0/2 interfaces, apply no switchport, assign the planned IPv4 /30 and IPv6 /64 addresses, and bring the ports up. Verify up/up status, the peer port with CDP, and direct IPv4 and IPv6 pings sourced from the local transit address.
3. Establish OSPFv2 and OSPFv3. Give each DIST a Loopback0 with IPv4 /32 and IPv6 /128 addresses. Use its IPv4 loopback as the router ID. Enable both protocols in area 0, select point-to-point network type on Gi0/2, and allow Hellos on that interface under both processes. Verify FULL neighbors, reciprocal OSPF loopback routes and loopback-sourced pings in both directions.
4. Advertise the campus VLANs. Enable both protocols on the VLAN interfaces (SVIs). Passive-interface default keeps the client-facing interfaces passive while the routed transit links exchange Hellos. HQ advertised nine VLAN prefixes per address family; each branch advertised ten.
5. Add EDGE01 and test its physical links. Connect EDGE01 Gi0/1 to DIST01 Gi1/1 and EDGE01 Gi0/2 to DIST02 Gi1/1. Configure a separate IPv4 /30 and IPv6 /64 on each link. Verify both interfaces, both CDP neighbors and direct pings in both families before testing dynamic routing.
6. Integrate EDGE01 into the area. Configure its Loopback0, enable both OSPF versions on the campus uplinks, and make the uplinks non-passive at both ends. On EDGE01, verify two FULL neighbors per protocol. Check every learned VLAN prefix against the IP plan, plus both DIST loopbacks and the DIST-to-DIST transit network.
7. Verify routed forwarding and save. Source pings from EDGE01 Loopback0 to a VLAN 99 SVI on DIST01 and a second SVI on DIST02 (VLAN 70 at HQ, VLAN 10 at both branches). Every IPv4/IPv6 target had a 5/5 run. Save the configurations on EDGE01, DIST01 and DIST02.
8. Verify the workstation path. On each VLAN 10 PC10, inspect its IPv4 address, gateway and IPv6 address. Ping the local EDGE01 IPv4 and IPv6 loopbacks. This exercises the access port, VLAN gateway and routed path together.

| Site | Process | PC10 IPv4 | EDGE01 loopbacks (IPv4 and IPv6) | OSPF prefixes learned at EDGE01 per family | PC10 ping results |
|---|---:|---|---|---|---|
| HQ | 10 | 10.10.20.11/23 | 10.10.0.3 and 2001:db8:10:ffff::3 | 12 (9 VLANs + 3 infrastructure prefixes) | IPv4 5/5; IPv6 3/5 then 5/5 |
| Hanoi | 20 | 10.20.14.11/25 | 10.20.0.3 and 2001:db8:20:ffff::3 | 13 (10 + 3) | IPv4 5/5; IPv6 3/5 then 5/5 |
| Da Nang | 30 | 10.30.15.11/25 | 10.30.0.3 and 2001:db8:30:ffff::3 | 13 (10 + 3) | IPv4 5/5; IPv6 3/5 then 5/5 |

## Troubleshooting observed during the runs

Direct pings across the DIST link could succeed while the OSPF neighbor table was empty. The interface detail showed No Hellos (Passive interface) under both protocols in Hanoi and under OSPFv3 in Da Nang. Applying no passive-interface GigabitEthernet0/2 under the affected process on both switches restored adjacency. The first workstation IPv6 ping lost two probes at each site; the repeat succeeded at all three. The transcripts do not establish the cause of the initial loss.

[HQ evidence](../../tests/evidence/routing/M3_HQ_DIST_transit.md) · [Hanoi evidence](../../tests/evidence/routing/M3_HN_DIST_transit.md) · [Da Nang evidence](../../tests/evidence/routing/M3_DN_DIST_transit.md)
