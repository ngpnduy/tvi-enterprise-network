# Addressing capacity, backbone and data-centre underlay

> Draft for the final report. Lab results from 21 December 2026 (GNS3, IOSv in place of vEOS).

## Addressing for current and 2030 demand

The brief asks for more than 4,000 users and 10,000 IoT devices now, and more than 10,000 users by 2030. Each site owns a /16; the plan keeps every subnet already configured in the lab and reserves the upper half of each /16 (`10.S.128.0/17`) for growth.

Current user subnets provide 4,244 addresses for 4,000 users, and ten IoT zones of /21 provide 20,360 addresses for 10,000 devices, with no zone above 1,000 devices. The brief gives totals only, so the split between sites is an assumption based on each site's role. Under that split, voice subnets in Hanoi and Da Nang are smaller than one phone per user, and user subnets lack the 30% growth margin.

For 2030 each site adds the same six VLANs from its reserve: three /21 user VLANs, one /20 voice VLAN, one /21 guest VLAN and a /24 for access-point management. This covers 10,000 users with 30% margin while the /16 and /48 summaries advertised over the WAN stay unchanged. A script checks the plan for overlaps and confirms that all 58 distribution-switch interface addresses in the exported configurations match it.

## Backbone and availability

The production design uses 1 Gbps to desks, two 10 Gbps uplinks from each access switch (one to each distribution switch), a 2 × 40 Gbps channel between the distribution pair, and four 40 Gbps uplinks per data-centre leaf. OSPF uses a 100 Gbps reference bandwidth so these speeds receive different costs.

Using assumed hardware failure and repair rates, every redundant layer exceeds 99.99%. A workstation with one network card depends on a single access switch and cable; it still reaches 99.996% in theory, but uses about a third of the yearly downtime budget, so critical servers need two network cards. Two Internet providers only reach the target if they share no cable route.

The lab cannot measure 10 or 40 Gbps or long-term availability. It measures failover: gateway failover lost two packets (T03) and the loss of one channel member lost at most about 16 seconds (T02).

## Data-centre underlay

The two-spine, two-leaf fabric uses OSPF on /31 links with loopbacks for router IDs and VXLAN tunnel endpoints. The Arista images could not boot two leaves on the 16 GB host, so the underlay was run on Cisco IOSv with the same addresses and ports; EVPN and VXLAN remain untested.

In the lab on 21 December, all four switches formed full OSPF adjacencies, each leaf reached the other's tunnel-endpoint address over two equal-cost paths through both spines, and pings between those addresses succeeded. When one spine's links were shut down during a continuous ping, 8 of 16,229 probes were lost, about 8 seconds: 3 seconds for the dead timer and roughly 5 seconds of the default delay before OSPF recalculates routes. This misses the team's 5-second target but is well under the 3-minute limit in the brief. Shortening that delay (`timers throttle spf`) should bring the loss close to the dead timer; this was not retested. Because the links in GNS3 stay up when the far end shuts down, the router had to wait for the dead timer; on real fibre, loss of light would be detected at once.

The data centre joins headquarters through OSPF area 1 as a not-so-stubby area. The distribution switches act as area border routers: they summarise tenant subnets to 10.10.204.0/22 for the campus and send only a default route into the data centre. In the lab the distribution switch image accepted this configuration, the adjacency came up and the campus side learned the tenant subnet together with the /22 summary. The default route did not reach the data centre, so tenant traffic could not return to the campus (0 of 20 pings). The likely cause is the test setup: the stand-in distribution switch had no other neighbour in the backbone area and so may not have acted as a border router. This was not confirmed and the boundary has not yet been tested on the real distribution switches.
