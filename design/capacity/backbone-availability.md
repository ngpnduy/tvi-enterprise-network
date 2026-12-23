# Backbone capacity and availability

Each access switch serves 48 gigabit ports over two 10 Gbps uplinks. Oversubscription rises from 2.4 to 4.8 when spanning tree blocks one link. Two 40 Gbps links form the distribution port channel. The proposed leaf layer uses four 40 Gbps uplinks per leaf for 480 Gbps of server capacity.

These are design estimates. GNS3 does not reproduce physical link speeds. Availability assumes independent failures. A component contributes MTBF / (MTBF + MTTR). Series paths multiply availability and redundant pairs multiply failure probabilities.

| Component | Availability | Annual downtime |
|---|---:|---:|
| Switch | 99.998000% | 10.5 min/year |
| Router | 99.997333% | 14.0 min/year |
| Link | 99.998400% | 8.4 min/year |
| Single ISP | 99.900000% | 525.6 min/year |
| Distribution pair and LACP | > 99.99999% | 0.021 s/year |
| Dual WAN | 99.999891% | 34 s/year |
| Access uplink to Internet | 99.999891% | 34 s/year |
| Single-homed workstation | 99.996291% | 19.5 min/year |
| Dual-homed fabric | > 99.99999% | 0.025 s/year |

A 99.99% target allows 52.56 minutes of downtime per year. A single access switch or endpoint link can still interrupt service. Shared power, software faults and convergence delays are outside this model.
