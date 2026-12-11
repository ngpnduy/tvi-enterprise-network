# HQ distribution transit verification

The operator added the Gi0/2 link between TVI-HQ-DIST01 and TVI-HQ-DIST02 in N2-dev. On DIST01, show interfaces GigabitEthernet0/2 description reported up/up with description L3-TO-TVI-HQ-DIST02-Gi0/2. An IPv4 ping sourced from 10.10.0.33 to 10.10.0.34 returned .!!!! (4/5, RTT 1/3/7 ms). Direct IPv4 reachability was observed. The following probes from DIST01 verified the direct link in both address families.

| Source | Destination | Replies | RTT min/avg/max |
|---|---|---|---|
| 10.10.0.33 | 10.10.0.34 | 5/5 | 1/1/3 ms |
| 2001:db8:10:f001::1 | 2001:db8:10:f001::2 | 5/5 | 1/2/7 ms |

## OSPF observed on TVI-HQ-DIST01

Both OSPFv2 and OSPFv3 showed neighbor 10.10.0.2 in FULL state on GigabitEthernet0/2. OSPFv3 reported local router ID 10.10.0.1, process 10.

| Remote loopback prefix | Route source | Distance / metric | Next hop on Gi0/2 |
|---|---|---|---|
| 10.10.0.2/32 | OSPF 10, intra-area | 110 / 2 | 10.10.0.34 |
| 2001:db8:10:ffff::2/128 | OSPF 10, intra-area | 110 / 1 | fe80::e41:7cff:fe1a:2 |

## OSPF observed on TVI-HQ-DIST02

Both neighbor tables showed 10.10.0.1 in FULL state on Gi0/2. DIST02 learned 10.10.0.1/32 via 10.10.0.33 (OSPF 10 intra-area, distance 110, metric 2) and 2001:db8:10:ffff::1/128 via fe80::e8d:a7ff:fe68:2 (OSPF 10 intra-area, distance 110, metric 1).

| Loopback-sourced IPv4 probe | Replies | RTT min/avg/max |
|---|---|---|
| DIST02 10.10.0.2 to DIST01 10.10.0.1 | 5/5 | 2/2/3 ms |
| DIST01 10.10.0.1 to DIST02 10.10.0.2 | 5/5 | 1/2/3 ms |

Both switches acknowledged copy running-config startup-config with [OK]. The following probes used the loopback addresses learned through OSPFv3.

| Loopback-sourced IPv6 probe | Replies | RTT min/avg/max |
|---|---|---|
| DIST02 2001:db8:10:ffff::2 to DIST01 2001:db8:10:ffff::1 | 5/5 | 1/1/1 ms |
| DIST01 2001:db8:10:ffff::1 to DIST02 2001:db8:10:ffff::2 | 5/5 | 1/1/1 ms |

Result: PASS for the HQ DIST pair on Gi0/2, including dual-stack adjacency, reciprocal loopback routes, loopback-sourced reachability and startup save acknowledgements. Campus VLAN advertisements, edge reachability, other sites and reload recovery require separate verification.

## HQ SVI preflight

The operator reported VLANs 10, 20, 30, 40, 50, 60, 70, 99 and 150 up/up on both distribution switches for both families. Their displayed primary IPv4 and per-switch global IPv6 addresses matched the HQ IP plan on all 18 SVIs. The global IPv6 address ending in ::1 on each VLAN matches the corresponding VRRP virtual address in the HQ configuration. Brief output does not show the deployed prefix lengths. OSPF advertisement of these prefixes and learning at an edge router still await verification.

## After enabling OSPF on the HQ SVIs

On both switches, the IPv4 and IPv6 OSPF interface summaries listed VLANs 10, 20, 30, 40, 50, 60, 70, 99 and 150 under process 10, area 0. IPv4 prefix lengths by VLAN were /23, /22, /24, /22, /21, /21, /25, /25 and /21 respectively. The SVIs showed WAIT and 0/0 neighbors in this capture. These fields alone do not verify passive mode.

Gi0/2 showed P2P and 1/1 neighbors in all four interface summaries. The IPv4 neighbor tables on both switches and the IPv6 table on DIST02 explicitly showed FULL. The pasted DIST01 IPv6 neighbor table ended at its header. Startup save acknowledgements recorded earlier predate the SVI changes. Learning the campus routes at an EDGE remains untested.

### Post-SVI verification and save

Both switches showed passive-interface default with GigabitEthernet0/2 as the sole exception under both router ospf 10 and ipv6 router ospf 10. Router IDs were 10.10.0.1 (DIST01) and 10.10.0.2 (DIST02). DIST01 explicitly confirmed OSPFv3 neighbor 10.10.0.2 FULL on Gi0/2 after the SVI change.

Both post-change startup saves returned [OK]: DIST02 compressed 9341 bytes to 4318 bytes, DIST01 compressed 9973 bytes to 4607 bytes. PASS for local participation of all nine HQ SVIs in area 0, passive configuration and post-change saving. EDGE route learning and reachability remain pending.

## HQ EDGE01 direct-link verification

EDGE01 reported Gi0/1 (10.10.0.38) and Gi0/2 (10.10.0.42) up/up. CDP mapped Gi0/1 to DIST01 Gi1/1 and Gi0/2 to DIST02 Gi1/1.

| EDGE01 link | IPv4 probe | IPv6 probe |
|---|---|---|
| Gi0/1 to DIST01 | 10.10.0.38 to 10.10.0.37: 4/5, RTT 1/2/3 ms | f002::2 to f002::1 under 2001:db8:10::/48: 5/5, RTT 1/1/5 ms |
| Gi0/2 to DIST02 | 10.10.0.42 to 10.10.0.41: 4/5, RTT 2/3/5 ms | f003::2 to f003::1 under 2001:db8:10::/48: 5/5, RTT 1/2/7 ms |

Both IPv4 probes missed the first echo and received the next four. EDGE01 OSPF and learned VLAN prefixes are pending.

## EDGE01 OSPF verification

EDGE01 saw both DIST neighbors FULL in OSPFv2 and OSPFv3: 10.10.0.1 on Gi0/1 and 10.10.0.2 on Gi0/2. The OSPFv3 table showed all nine HQ VLAN /64 prefixes (10, 20, 30, 40, 50, 60, 70, 99, 150) at [110/2], each with equal-cost paths through both distribution switches. It also showed both remote loopbacks and the DIST-to-DIST transit prefix.

The visible IPv4 output confirmed both DIST loopbacks, the DIST transit prefix and VLANs 99 (10.10.1.0/25), 70 (10.10.2.0/25) and 20 (10.10.4.0/22). The transcript stopped during the VLAN 20 entry. Routes for the remaining six IPv4 VLANs, loopback-sourced reachability from EDGE01 and post-EDGE startup saves await evidence.

### Complete IPv4 prefix check and first routed SVI probes

EDGE01 reported 12 OSPF IPv4 prefixes: all nine HQ VLAN subnets from the IP plan, both DIST loopbacks and the DIST-to-DIST transit subnet. Together with the earlier IPv6 table this verifies learning all nine HQ VLAN prefixes in both address families. The filtered IPv4 output shows the first line per prefix.

| EDGE01 loopback source | Target SVI | Replies | RTT min/avg/max |
|---|---|---|---|
| 10.10.0.3 | DIST01 VLAN 99, 10.10.1.2 | 4/5 | 1/2/6 ms |
| 2001:db8:10:ffff::3 | DIST01 VLAN 99, 2001:db8:10:99::2 | 4/5 | 2/3/4 ms |
| 10.10.0.3 | DIST02 VLAN 70, 10.10.2.3 | 5/5 | 1/1/2 ms |
| 2001:db8:10:ffff::3 | DIST02 VLAN 70, 2001:db8:10:70::3 | 4/5 | 1/1/2 ms |

Each 4/5 run missed its first echo. All four targets replied. Repeat probes and startup saves for the new EDGE adjacencies remain pending.

### EDGE01 routed SVI rechecks and startup saves

The three repeated probes from EDGE01 Loopback0 all received 5/5 replies. RTT min/avg/max was 1/2/3 ms to 10.10.1.2, 1/1/3 ms to 2001:db8:10:99::2 and 1/1/2 ms to 2001:db8:10:70::3. The first IPv4 probe to 10.10.2.3 had already received 5/5.

After the EDGE OSPF changes, DIST01 saved its running configuration (10233 bytes compressed to 4685), DIST02 saved its running configuration (9601 bytes compressed to 4400), and EDGE01 saved its running configuration. All three consoles reported [OK].

PASS for HQ EDGE01 dual-stack routing to the two tested SVIs, learning all nine HQ VLAN prefixes through OSPFv2/v3, and saving the three devices. End-host forwarding to EDGE01, HQ service applications, EDGE02 and routing at the other sites require separate evidence.

### VLAN 10 client to EDGE01 Loopback0

TVI-HQ-PC10 reported 10.10.20.11/23 with gateway 10.10.20.1 and 2001:db8:10:10::11/64 with router link-layer address 00:00:5e:00:02:0a. All five IPv4 probes to 10.10.0.3 received replies. For 2001:db8:10:ffff::3, sequences 1 and 2 timed out; sequences 3 through 5 received replies (3/5). IPv6 reachability was observed. The repeat received all five replies (TTL 63, 5.513 to 10.368 ms). PASS for routed IPv4 and IPv6 reachability from HQ PC10 to EDGE01 Loopback0. The cause of the two timeouts has not been established.
