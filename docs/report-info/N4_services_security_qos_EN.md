# Network services, security and QoS

> Draft for the final report. Items marked **[pending]** need lab evidence. Replace each marker with the measured result or state that the test was not run.

## Network services

Two Ubuntu servers in VLAN 70 at headquarters provide DHCP, DNS, NTP and log collection for all three sites. Distribution switches relay DHCP requests from 25 client subnets to both servers.

| Service | TVI-HQ-SRV01 (10.10.2.11) | TVI-HQ-SRV02 (10.10.2.12) | When SRV01 fails |
|---|---|---|---|
| DHCPv4 (Kea) | Primary | Hot standby with a copy of every lease | SRV02 takes over the same pools |
| DNS (BIND 9) | Primary zone | Secondary zone, signed transfers | Clients hold both addresses |
| NTP (chrony) | Stratum 10 lab clock | Follows SRV01 | SRV02 serves at stratum 11 |
| Syslog | Collector | Collector | Devices send to both |

VLAN 10 clients at all three sites renewed leases and resolved the server name (T04). In the [HQ GNS3 failover test](../../tests/evidence/services/T15_HQ_2026-12-20.md), SRV02 entered PARTNER-DOWN about 14 seconds after Kea and BIND stopped on SRV01. SRV02 assigned PC20 a new lease and renewed PC10's existing address. PC20 resolved the secondary server's name with DNS explicitly set to 10.10.2.12. Both servers returned to HOT-STANDBY about 11 seconds after restart. SRV01 then served PC30. The latest leases for all three clients matched on both servers. The timings describe HA state changes. Client downtime was not measured.

Both servers run on one physical host, so this design protects against a server failure and not against the loss of that host. If the two servers lose contact with each other while both still run, both will answer clients. A production deployment would use separate hosts and a more cautious failover threshold.

IPv6 clients configure their own addresses from router advertisements. The distribution switches supply DNS addresses through stateless DHCPv6.

## Access control

Traffic is filtered where it enters the network, on the VLAN interfaces of both distribution switches. The rules come from one policy table covering IPv4 and IPv6. A script turns that table into switch configuration, which keeps the six distribution switches consistent.

| Zone | Allowed | Denied |
|---|---|---|
| Corporate (VLAN 10, 20, 30) | Other corporate VLANs, DNS, NTP, web access, DC applications on HTTPS | Management network, Guest, IoT |
| Guest (VLAN 40) | DHCP, DNS, web access | Every internal address, including its own gateway |
| IoT (VLAN 50, 150–152) | DHCP, DNS, NTP | Everything else, including the Internet |
| Voice (VLAN 60) | Voice endpoints at all sites, DNS, NTP | Everything else |
| Management (VLAN 99) | SSH to network devices and servers | Other sources cannot open SSH to these devices |

IPv6 needs the same rules as IPv4. In this lab IPv6 traffic is routed by the second distribution switch even when the first is active, so filtering only the first would have left a gap. Gateway redundancy messages are explicitly allowed, because a default deny on these interfaces would otherwise break HSRP and VRRP.

Results for allowed and denied traffic: **[pending T08]**.

The access lists are stateless and filter by address and port. They do not inspect applications or identify users. Traffic leaving the management VLAN is not filtered at its gateway. Rogue router advertisements cannot be blocked at the access port, because the switch image rejected RA guard.

## Internet access

Each site reaches the Internet through its own edge router. Corporate and Guest addresses are translated to the WAN address. Traffic between sites is excluded from translation and stays in the IPsec tunnels. IoT and management addresses are not translated. The WAN interface accepts tunnel and routing traffic from known peers and replies to sessions opened from inside. IPv6 is not translated, but follows the same inbound rule.

Local breakout and translation: **[pending T07]**.

## Quality of service

Edge routers mark traffic as it arrives from the LAN, so a workstation cannot claim voice priority by setting its own markings.

| Class | Marking | Treatment at the 2 Mbps lab bottleneck |
|---|---|---|
| Voice | EF | Strict priority, up to 20% |
| Video | AF31 | At least 35% |
| Routing protocols | CS6 | At least 5% |
| Guest | CS1 | Shares the remainder |
| Other | Default | Shares the remainder |

The router copies the marking to the outer packet before encryption, so the WAN queue can still recognise voice inside the tunnel. The 2 Mbps limit is artificial and creates congestion on demand. It says nothing about the throughput of real links.

| Run | Voice loss | Voice added delay (95th percentile) | Video loss | Bulk loss |
|---|---|---|---|---|
| No congestion | **[pending T10]** | | | |
| Congestion, no priority | | | | |
| Congestion, with priority | | | | |
