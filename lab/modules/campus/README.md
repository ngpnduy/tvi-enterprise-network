# Milestone 3 campus handoff — 5 December target

LAN evidence for all three sites is in tests/evidence/lan/T02-T03_HQ_2026-12-05.md and T02-T03_HN-DN_2026-12-05.md. The test PCs used static addresses. Campus OSPF, integrated services and an applied automation canary still require live results. The HQ–Hanoi WAN sample is recorded in tests/evidence/wan/M2_HQ_HN_sample.md. Use the existing configurations/{hq,hanoi,danang} edge intended files for WAN integration after interface mapping. Keep the DC fabric on the separate module; the host handoff records CAP-RAM and the conditions for retry.

## Campus routing — repeat HQ, Hanoi, Da Nang

Use one module at a time. Coordinate with the owner of any active project. Start with the campus DIST pair for one site; use the host's measured free RAM before adding nodes. On both Cisco consoles collect:

```text
show clock
show ip interface brief
show ipv6 interface brief
show cdp neighbors
show interfaces GigabitEthernet0/2 switchport
show interfaces trunk
show etherchannel summary
show ip protocols
show ipv6 protocols
```

In the GNS3 topology verify the physical cable goes from DIST01 Gi0/2 to DIST02 Gi0/2 and check both edge uplinks against design/link-map.csv. A shutdown interface may have no CDP neighbor. Preserve the management path and all L2 trunks. Capture the current configuration privately before changes. Pause at a wiring or addressing conflict.

From the VS Code terminal, print one overlay at a time (replace the hostname for each node):

```sh
python3 lab/modules/campus/render.py ospf TVI-HQ-DIST01
```

Review the preview against the actual node. The overlay configures three planned transit ports, the loopback and passive SVI advertisements. Existing SVI addresses and FHRP settings come from the LAN configuration. The EDGE overlay configures only campus OSPF. Use the matching Cisco console after checking all affected interfaces. Never paste an overlay into the independent two-router sample. For HN and DN select their inventory hostnames and repeat.

On each DIST use show ip ospf neighbor, show ipv6 ospf neighbor, show ip route ospf and show ipv6 route ospf. From an EDGE, confirm remote loopbacks, a client subnet and VLAN 99 are learned for both families. Ping the remote DIST loopback from Loopback0 in both directions and ping a real client from a different subnet. From a client verify gateway and routed IPv4/IPv6 reachability. A two-DIST run only verifies that pair. Record actual active peers for each stage. Once verified use copy running-config startup-config and capture the save acknowledgement for each device.

## Primary HQ services and branch relay

Use a dedicated HQ server attached to ACC01 Gi1/3 in VLAN 70. Preserve the independent sample. Confirm the actual Ubuntu NIC, switch access VLAN, return route and static allocations. On the HQ server configure 10.10.2.11/25, 2001:db8:10:70::11/64 and gateways 10.10.2.1 and fe80::1 via that NIC. For a runtime-only lab use ip addr add and ip route add on the console; verify both gateways first. The templates assume lab0. Use the offline media procedure in docs/host-modules-handoff-2026-12-10.md to install kea-dhcp4-server, bind9, chrony and rsyslog.

Preview the primary Kea configuration and the per-switch relay from the VS Code terminal:

```sh
python3 lab/modules/campus/render.py kea
python3 lab/modules/campus/render.py relay TVI-HN-DIST01
```

The primary scopes use the draft IP plan and reserve the first ten pool addresses for coexistence with existing static test PCs. Check actual static addresses before activation. Without a working secondary, advertise only primary DNS. Stage both relay destinations on client SVIs for each DIST. VLANs 70, 99 and 999 have no client scope. Run only one independent DHCP primary. Scope selection for clients depends on the relay address and a routed return path.

On the HQ guest back up affected files before installing reviewed contents. Place the Kea output in /etc/kea/kea-dhcp4.conf. The configurations/services/hq-primary directory contains named.conf.options, named.conf.local and db.lab.tvi.test for /etc/bind/, chrony-lab.conf for /etc/chrony/conf.d/ and 40-tvi-lab.conf for /etc/rsyslog.d/. The NTP canary admits management prefixes. For this test source IOS NTP and syslog from Vlan99. Check the existing chrony confdir directive and ensure imudp is loaded once. Validate before restarting:

```sh
sudo kea-dhcp4 -t /etc/kea/kea-dhcp4.conf
sudo named-checkconf -z
sudo chronyd -p >/dev/null
sudo rsyslogd -N1
```

Restart the validated services and inspect the current startup journal, listeners and chronyc tracking. From an HQ client collect a fresh lease, DHCP options and UDP/TCP authoritative DNS replies to the primary. From a real management source verify NTP association and synchronization (show ntp associations/detail and show ntp status), then send a unique test log and correlate its hostname, tag and time at /var/log/tvi-campus.log. Record any active ACL or missing return path. A local clock in an isolated lab verifies distribution of lab time only. Leave T04/T15 pending until their own tests run.

## Automation

Use automation/README.md for the single-device plan, reviewed apply, before/after capture and repeat. Ask for host assistance only for unavailable project access, host connectivity/compute, or resources that cannot be changed from the operator's GNS3 session.
