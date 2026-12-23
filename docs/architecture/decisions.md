# Routing and design decisions

## Campus boundaries

Each site owns a /16 and a /48. Each routed VLAN gets an IPv6 /64. The first 20 usable IPv4 addresses are reserved for infrastructure. The [address plan](../../design/addressing/ip-plan.csv) distinguishes planned host demand from measured use. The [expansion model](../../design/capacity/capacity-2030.md) identifies shortfalls even where the combined address total appears sufficient.

| Site | IPv4 | IPv6 | OSPF process |
| --- | --- | --- | --- |
| Ho Chi Minh City | 10.10.0.0/16 | 2001:db8:10::/48 | 10 |
| Hanoi | 10.20.0.0/16 | 2001:db8:20::/48 | 20 |
| Da Nang | 10.30.0.0/16 | 2001:db8:30::/48 | 30 |

HSRP provides the IPv4 gateway and VRRPv3 provides the IPv6 gateway. The two distribution switches use LACP between them. Access uplinks terminate on independent switches, so spanning tree controls their forwarding state.

## Routing policy

The two providers use AS 65100 and 65200. The primary path receives local preference 200 and the alternate 150. Distribution sees the corresponding external OSPF metrics of 10 and 20. Tunnel routes carry enterprise summaries. The ISP-facing sessions supply Internet reachability.

NAT excludes internal IPv4 destinations. Floating discard routes cover 10.0.0.0/8 and the remote IPv6 site aggregates at distance 254. These routes prevent a missing enterprise route from falling through to an ISP default. The [edge outage](../../tests/evidence/wan/T07_edge_failure_2026-12-23.md) shows why recursive next-hop resolution also matters.

## Data center

The intended fabric uses two spines as EVPN route reflectors and two leaves as VTEPs. The [two-leaf capture summary](../../tests/evidence/dc/B13_7_icmp_pairs.csv) covers encapsulation. The [IOSv model](../../configurations/datacenter/underlay/) isolates OSPF and the campus NSSA boundary. Full-fabric validation remains open.

## Design studies

The [report](../report-latex/main.pdf) compares SD-WAN with MPLS, describes an identity-aware access path through ZTNA and security services, and maps wireless clients to campus policies. These were design exercises. The lab used the routed IPsec topology described above.
