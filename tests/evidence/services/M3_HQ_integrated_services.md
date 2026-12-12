# HQ integrated services — N2-dev

The operator's pre-boot API readback for TVI-HQ-SRV01 confirmed one adapter, Ethernet 0, MAC 52:54:00:12:34:00 and CD/DVD TVI-HQ-SRV01-offline-seed.iso. The operator then reported connecting the cable and starting the server. Guest initialization, NIC naming, switch VLAN membership and service operation await live checks.

## Guest and access port preflight

Cloud-init reported done. The guest hostname was tvi-hq-srv01. The lab0 interface was UP/LOWER_UP with MAC 52:54:00:12:34:00 and only fe80::5054:ff:fe12:3400/64. No IPv4 routes were displayed. The cidata volume on sr0 was mounted at /mnt/tvi-media. On TVI-HQ-ACC01, Gi1/3 was connected and operating as a static access port in VLAN 70 (SERVERS). PASS for guest initialization and access-port configuration. Static addressing, gateway reachability and service acceptance remain pending.

## SRV01 static addressing and initial gateway checks

Ubuntu reported lab0 UP with 10.10.2.11/25, 2001:db8:10:70::11/64 and fe80::5054:ff:fe12:3400/64. Static default routes pointed to 10.10.2.1 and fe80::1 on lab0. IPv4 gateway reachability passed (4/4, mean RTT 4.739 ms). The interface-bound IPv6 echo to fe80::1 returned 0/4 with a source-selection warning; its displayed source was ::. This output does not establish the cause. IPv6 virtual gateway reachability remains unverified pending scoped source and real/virtual address checks.

The two explicitly link-local-source ping commands failed locally with "bind icmp socket: Invalid argument"; neither command tested peer reachability. A ping from 2001:db8:10:70::11 to DIST01 Loopback0 (2001:db8:10:ffff::1) received 0/4 replies. The lab0 neighbor table showed "fe80::1 router FAILED". At the time of the check SRV01 could not resolve the configured IPv6 next hop to a MAC. Reachability to DIST01's own VLAN 70 address and the live VRRP state still require verification.

SRV01 received 4/4 IPv6 replies from DIST01's on-link address 2001:db8:10:70::2 (mean 5.389 ms). Ubuntu marked this neighbor REACHABLE at 0c:8d:a7:68:80:46 while fe80::1 remained FAILED. DIST01 showed Vlan70 up/up, FE80::2 [UNA], virtual FE80::1 [OOD] and global virtual 2001:db8:10:70::1 [OOD/VIRT]. VRRP IPv6 group 70 reported MASTER, priority 110, local master FE80::2 and group address FE80::1. Virtual next-hop resolution remains unverified; no packet trace was supplied.

During a 10-second SRV01 capture, three unicast Neighbor Solicitations for fe80::1 went from 52:54:00:12:34:00 to 00:00:5e:00:02:46 (VRRP IPv6 group 70). No matching Neighbor Advertisement appeared at lab0. The off-link loopback ping returned 0/3, the filter reported no kernel drops, and the neighbor ended FAILED. This capture shows unsuccessful unicast probing of a known MAC; initial multicast resolution and where any response was lost remain unverified.

After deleting the lab0 neighbor entry for fe80::1, SRV01 sent multicast Neighbor Solicitations and received two solicited Neighbor Advertisements for fe80::1 from 00:00:5e:00:02:46. The entry ended REACHABLE. The capture showed all four Echo Requests from 2001:db8:10:70::11 to 2001:db8:10:ffff::1 addressed to that virtual Ethernet MAC, with no Echo Reply seen at lab0 (0/4; zero kernel capture drops). Fresh multicast resolution succeeded in this run. The point of loss on the echo request/reply path remains unknown.

ACC01 learned the VRRP MAC 0000.5e00.0246 on Gi0/0 and the server MAC 5254.0012.3400 on Gi1/3, both dynamic in VLAN 70. DIST01 Loopback0 was up/up with 2001:db8:10:ffff::1. Its VLAN 70 neighbor table mapped both SRV01 IPv6 addresses to 5254.0012.3400 in STALE state. A DIST01 ping sourced from that loopback to 2001:db8:10:70::11 returned 0/5. There was no simultaneous server-side capture of this reverse probe; the loss direction remains undetermined.

## Simultaneous IPv6 capture on SRV01 during two DIST01 probes

| DIST01 source | Observed at SRV01 lab0 | Echo reply Ethernet destination | DIST01 result |
|---|---|---|---|
| VLAN 70 real address 2001:db8:10:70::2 | Five requests and five matching replies, ID 8537, seq 0–4 | 0c:8d:a7:68:80:46 (physical) | 5/5, RTT 1/1/3 ms |
| Loopback0 2001:db8:10:ffff::1 | Five requests and five matching replies, ID 1490, seq 0–4 | 00:00:5e:00:02:46 (VRRP group 70) | 0/5 |

Three unicast Neighbor Solicitations to the virtual MAC also appeared without a matching advertisement in the capture. The server captured 29 ICMPv6 packets with zero kernel drops. The echo requests reached Ubuntu and it emitted the replies in both tests. The failing replies have not yet been observed on the ACC01–DIST01 uplink; the exact loss point is unknown.

## HQ IPv6 connectivity with both distribution switches online

The VLAN 70 trunk capture on ACC01 Gi0/0 to DIST01 Gi0/3 showed four matching loopback echo replies (ID 9026, sequences 0–3) addressed to 0000.5e00.0246. With DIST02 offline, SRV01 reached the EDGE01 loopback 0/5 via fe80::1 and 5/5 via fe80::2. The temporary host route was removed.

After DIST02 started, DIST01 remained MASTER and DIST02 reported BACKUP on VLANs 10 and 70. PC10 reached EDGE01 5/5. SRV01 initially reached EDGE01 4/5 via fe80::1. In the final probes SRV01 reached DIST01 Loopback0 (2001:db8:10:ffff::1) and EDGE01 Loopback0 (2001:db8:10:ffff::3) 10/10 each. PASS for these two IPv6 paths with both switches online. The cause of the failure with DIST02 offline remains open. Service acceptance is pending.

## Authoritative DNS on SRV01

BIND9 was installed and named reported active. On SRV01, dig queried tvi-hq-srv01.lab.tvi.test. with recursion disabled. Both responses returned NOERROR with the aa flag, one answer and a TTL of 300 seconds.

| DNS endpoint | Record | Answer |
|---|---|---|
| 10.10.2.11 | A | 10.10.2.11 |
| 2001:db8:10:70::11 | AAAA | 2001:db8:10:70::11 |

PASS for authoritative lookups from the server itself over IPv4 and IPv6. A client lookup from another VLAN is pending.

## HQ VLAN 10 DNS query from PC10

PC10 used 10.10.2.11 as its manually configured DNS server and reported "Cannot resolve tvi-hq-srv01.lab.tvi.test". On its access link, the capture recorded query ID 9472 from 10.10.20.11:55386 and a matching authoritative A answer (10.10.2.11) addressed to 10.10.20.11:55386 and PC10's Ethernet address 00:50:79:66:68:00. Both UDP checksums validated. DNS request and reply delivery to the PC10 link passed. Name resolution in VPCS remains unresolved.

PC10 reported VPCS 0.8.3 and also failed with a trailing dot. The BIND primary has recursion disabled. This matches the VPCS resolver issue fixed in [GNS3/vpcs PR 65](https://github.com/GNS3/vpcs/pull/65) and released in [v0.8.5](https://github.com/GNS3/vpcs/releases/tag/v0.8.5). Retesting on a patched client remains pending.

SRV01 also returned an authoritative A answer over TCP for tvi-hq-srv01.lab.tvi.test. (10.10.2.11, TTL 300). A query for missing.lab.tvi.test. returned authoritative NXDOMAIN with the zone SOA serial 2026121002. Both queries targeted 10.10.2.11 from SRV01.

Member 4 handoff: update VPCS on the GNS3 compute running N2-dev / TVI-HQ-PC10 to version 0.8.5 or later. After restarting PC10, check the version and DNS setting (10.10.2.11), then retry ping by the server's full DNS name.

### PC10 retest after the host update

PC10 reported VPCS 0.8.5. Its ping command resolved tvi-hq-srv01.lab.tvi.test to 10.10.2.11 and received all five IPv4 echo replies (TTL 63). PASS for client-side A record resolution and IPv4 reachability from HQ VLAN 10 to SRV01 in VLAN 70. This closes the PC10 retest requested above.

## HQ NTP from the DIST01 management VLAN

SRV01 ran chrony 4.5-1ubuntu4.2, listened on 10.10.2.11:123/UDP and reported local reference stratum 10. DIST01 selected 10.10.2.11 as its system peer and reported synchronized at stratum 11. At 09:25:36 the SRV01 lab0 capture recorded an NTPv4 client request from 10.10.1.2:123 to 10.10.2.11:123 and a server reply in the reverse direction. Chrony recorded 8 NTP requests and 0 drops for 10.10.1.2. PASS for HQ lab time distribution from SRV01 to DIST01 via Vlan99. The secondary server and external time accuracy were not tested.

## HQ syslog from DIST01 to SRV01

Rsyslog listened on 10.10.2.11:514/UDP. DIST01 reported informational trap logging. The collector recorded the test message in /var/log/tvi-campus.log:

```text
2026-12-11T09:30:44.995462+00:00 10.10.1.2 114: Dec 11 09:30:35.934: %SYS-6-USERLOG_INFO: Message from tty0(user id: ): TVI-SYSLOG-HQ-DIST01-TEST01
```

PASS for delivery and persistence of the tagged DIST01 message at the primary collector. The recorded sender is the DIST01 VLAN 99 address 10.10.1.2.

## First DHCPv4 lease on HQ VLAN 10

PC10 completed DORA and reported 10.10.20.21/23, gateway 10.10.20.1, DNS and DHCP server 10.10.2.11, and domain lab.tvi.test. At 09:38:39 Kea recorded two DHCP4_LEASE_ALLOC lines with the same transaction ID (0x45cdb024), MAC (00:50:79:66:68:00), address and 3600-second lifetime. These observations confirm one client lease. Renewal and DNS with this lease remain to be verified for HQ. T04 also requires HN and DN results.

HQ VLAN 10 client retest: VPCS dhcp -r reported DORA and returned the same address, 10.10.20.21/23. PC10 showed 3594 seconds remaining of a 3600-second lease, gateway 10.10.20.1, DHCP/DNS server 10.10.2.11 and domain lab.tvi.test. It resolved tvi-hq-srv01.lab.tvi.test to 10.10.2.11 and received 5/5 ping replies. PASS for this client-requested lease refresh and DNS lookup at HQ. Automatic T1 renewal was not observed. HN and DN still require their own T04 evidence.

## Hanoi VLAN 10 reachability before enabling DHCP relay

The operator reported 5/5 IPv4 echo replies from SRV01 (10.10.2.11) to the probe sourced from HN-DIST01 Vlan10 (10.20.14.2). HN-PC10 also reached SRV01 with its static configuration. This confirms the routed path before the Hanoi DHCP test.

HN-PC10 (00:50:79:66:68:03) completed DORA and received 10.20.14.21/25 from HQ Kea at 10.10.2.11. The client reported gateway 10.20.14.1, DNS 10.10.2.11, domain lab.tvi.test and 3598 seconds remaining on a 3600-second lease. It resolved tvi-hq-srv01.lab.tvi.test to 10.10.2.11 and received 5/5 IPv4 echo replies. PASS for the first Hanoi VLAN 10 lease and DNS lookup across the WAN. Client-requested lease refresh is pending.

HN-PC10 ran dhcp -r and reported DORA with the same address (10.20.14.21/25). Its lease showed 3595 seconds remaining of 3600, gateway 10.20.14.1 and DNS/DHCP server 10.10.2.11. It resolved tvi-hq-srv01.lab.tvi.test to 10.10.2.11 and received all five replies. PASS for the Hanoi VLAN 10 client-requested refresh and DNS lookup. Da Nang remains pending for T04.

## Da Nang VLAN 10

The operator reported that DN-DIST01 reached SRV01 from 10.30.15.2 (5/5) and DN-PC10 also reached SRV01 using its static address. Both the initial DHCP request and the client-requested refresh then returned DORA with 10.30.15.21/25 and gateway 10.30.15.1. The operator reported that the final hostname ping succeeded and that the DN-DIST01 relay configuration was saved. Post-refresh show ip output is pending to verify the client DNS option, DHCP server identifier and lease lifetime.

Final DN-PC10 readback: DNS 10.10.2.11, DHCP SERVER 10.10.2.11, DHCP LEASE 3474 remaining with lifetime/T1/T2 of 3600/1800/3150 seconds. T04 PASS for client-requested lease refresh, gateway, DNS options and server hostname resolution on VLAN 10 at HQ, Hanoi and Da Nang.
