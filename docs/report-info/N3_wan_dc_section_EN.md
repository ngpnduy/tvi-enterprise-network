# Report draft — WAN, Overlay Routing and Data Center (Person 3)

> Draft for the Technical Explanation Report (English). Sections marked **[EVIDENCE PENDING]** must be filled with real CLI output from the lab before submission. Do not state results that have not been measured.

## 1. Design goals tied to TVI

TVI's legacy hub-and-spoke WAN suffered from latency, a single provider and no clear separation between Internet and inter-site traffic. The new WAN must (1) survive the loss of any single ISP, edge router or tunnel, (2) keep inter-site traffic encrypted, (3) let each branch reach the Internet locally instead of through HQ, and (4) carry IPv4 and IPv6. The HQ data center must give the Hanoi AI/R&D workloads a scalable Layer-2/Layer-3 fabric without stretching campus VLANs across the country.

## 2. WAN architecture

Each site (HCMC HQ AS65010, Hanoi AS65020, Da Nang AS65030) has two edge routers. EDGE01 connects to ISP-A (AS65100) and EDGE02 to ISP-B (AS65200), so every site is dual-homed to two independent providers. Over each provider, HQ runs one GRE-over-IPsec tunnel to each branch, giving every branch two independent encrypted paths to HQ.

**Why eBGP to the ISPs.** BGP is the only protocol an ISP will accept at the demarcation point and it lets each edge receive a default route that disappears the moment the provider fails. Inbound filters accept only the default route; outbound filters advertise nothing over IPv4 (traffic is translated by PAT) and only the site /48 over IPv6.

**Why eBGP over the overlay, one private AS per site.** Using a separate AS per site turns each site into a clean routing domain: OSPF never forms adjacencies across the Internet, and only summarized prefixes (one /16 and one /48 per site) cross the WAN. The AS-path also prevents routing loops when HQ acts as transit between Hanoi and Da Nang. This mirrors how an MPLS L3VPN or SD-WAN fabric would peer with each site, so the design can migrate to those transports without changing site routing.

**Why GRE over IPsec (IKEv2).** IPsec provides confidentiality for Executive/Finance traffic. GRE inside IPsec transport mode was chosen over a pure IPsec VTI because GRE carries IPv4 and IPv6 in one tunnel on the IOSv image, supporting dual-stack without a second tunnel per path. IKEv2 with AES-256, SHA-256 and DH group 14 is used; dead-peer detection runs every 10 seconds.

**Path selection.** Routes learned over ISP-A tunnels receive local-preference 200 and over ISP-B tunnels 150, at both hub and spoke, so traffic is symmetric in normal operation (simpler QoS and troubleshooting). Each tunnel is pinned to its provider with a host route to the far end's WAN address, so a failed provider takes its tunnels down instead of silently rerouting them.

**Internet exit and failover.** An edge originates a default route into OSPF only while it holds a default from its own ISP; iBGP between the two edges deliberately never carries the default. Other sites' aggregates are redistributed from BGP into OSPF one way only, and because IOS does not redistribute iBGP-learned routes, only the edge that currently holds the best eBGP path injects them. When ISP-A fails at a site, EDGE01 withdraws both the default and the remote aggregates, and the distribution layer moves to EDGE02 automatically. Overlay BGP timers of 5/15 seconds bound the time a branch keeps using a dead tunnel.

**Fail-closed.** Each edge has floating Null0 routes (administrative distance 254) for 10.0.0.0/8 and for other sites' IPv6 /48s. If every tunnel to a site is lost, enterprise traffic is dropped rather than leaking unencrypted to the Internet.

**Summarization.** Each edge redistributes only the two distribution switches' loopbacks into BGP and advertises a `summary-only` /16 and /48 aggregate built from them. The aggregate exists only while the edge can still reach a distribution switch, so an isolated edge stops attracting traffic (conditional aggregation, chosen over static Null0 routes with IP SLA tracking because it relies only on the routing table).

## 3. Data center fabric

A two-spine, two-leaf Arista vEOS fabric at HQ (10.10.200.0/21) uses OSPF as the underlay and MP-BGP EVPN (iBGP AS65040, spines as route reflectors) as the control plane, with a VXLAN data plane. VLAN 110 and 120 map to VNIs 10110 and 10120; the tenant VRF TENANT1 uses L3VNI 50001 with symmetric IRB and an anycast gateway on every leaf.

EVPN learns MAC and IP addresses through BGP instead of flooding, which directly addresses TVI's broadcast-storm problem and lets the fabric add leaves for AI compute without redesign. Route reflectors keep the number of BGP sessions linear in the number of leaves. Each leaf has its own routed border link (inside the tenant VRF) to a different HQ distribution switch, so there is no single border; the DC underlay never appears in the campus routing table. The border runs OSPF as a totally-stubby NSSA: the DC receives only a default route and the campus receives only the tenant summary 10.10.204.0/22. DC prefixes reach branches inside the HQ 10.10.0.0/16 aggregate.

## 4. Advanced technologies: implemented vs. design-only

| Technology | Status in lab |
|---|---|
| Dual ISP, eBGP, IPsec overlay, WAN failover, local breakout | Implemented (evidence: T06, T07) |
| EVPN-VXLAN fabric | Implemented if the image feasibility test passes; otherwise design-only with recorded reason (T11) |
| SD-WAN controller, application-aware routing, MPLS L3VPN | Design only (see Advanced Design section); the lab's BGP/IPsec is not called SD-WAN |

## 5. Verification [EVIDENCE PENDING]

- `show bgp ipv4 unicast summary` / `show bgp ipv6 unicast summary` on TVI-HQ-EDGE01 — ISP and overlay peers Established.
- `show crypto ikev2 sa`, `show crypto ipsec sa` — encaps/decaps counters increasing with traffic.
- `show bgp ipv4 unicast 10.20.0.0/16` on TVI-HQ-EDGE01 — best path via Tunnel1 (TUN-HQHN-A), local-preference 200.
- `traceroute` from a Hanoi client to an HQ server — path through the tunnel; to the simulated Internet server 203.0.113.20 — exits locally at Hanoi.
- Failover: continuous ping HN→HQ while `shutdown` on TVI-HQ-EDGE01 Gi0/0; record lost packets and convergence time.
- `show bgp evpn summary`, `show bgp evpn route-type mac-ip`, `show vxlan address-table`, host-to-host ping across leaves and across VNIs; spine failure test.

## 6. Limitations

IOSv and vEOS-lab cannot demonstrate 10/40 Gbps or 99.99 % availability; the lab proves behavior, not capacity. The WAN overlay is hub-and-spoke and active/standby; dynamic full mesh and per-application load balancing belong to the SD-WAN design. Lab hosts have a single NIC, so the access link remains a single point of failure.
