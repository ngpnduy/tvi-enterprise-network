# Isolated DHCP/DNS sample — runtime evidence, 10 December 2026

**Result: PASS for initial DHCPv4 acquisition and authoritative DNS on the isolated two-node segment.**

Source: operator-supplied Ubuntu console output from TVI-HQ-SRV01 and LAB-DHCP-DNS-CLIENT in M4-services-ready. The setup script recorded its backup at /root/tvi-services-backup.s9nSD8a1.

## Console excerpts

```text
2026-12-10 15:29:45.175 INFO  [kea-dhcp4.dhcpsrv/2071.134315541166528] DHCPSRV_CFGMGR_NEW_SUBNET4 a new subnet has been added to configuration: 172.31.250.0/24 with params: valid-lifetime=3600
2026-12-10 15:29:45.175 INFO  [kea-dhcp4.dhcpsrv/2071.134315541166528] DHCPSRV_CFGMGR_ADD_IFACE listening on interface lab0
zone lab.tvi.test/IN: loaded serial 2026121001
OK
```

The Kea configuration check also reported DHCPSRV_MT_DISABLED_QUEUE_CONTROL and DHCP4_RESERVATIONS_LOOKUP_FIRST_ENABLED warnings. The script continued through BIND validation and both service restarts. The final systemctl checks for named and kea-dhcp4-server each returned active.

Client lease acquisition, DHCP options, reachability, UDP/TCP DNS answers and the matching server lease were pending at this checkpoint. T04 and T15 retain their existing NOT_RUN status.

## Client acquisition attempt at 15:30:49 UTC

LAB-DHCP-DNS-CLIENT reported repeated DISCOVER transmissions on lab0 with MAC 52:54:00:12:35:00 and transaction ID 0x637fe419. Console excerpts:

```text
can't create /var/lib/dhcp/tvi-sample.zrLI0k6b: Permission denied
No DHCPOFFERS received.
No working leases in persistent database - sleeping.
Can't create /run/tvi-sample-dhclient.pid: Permission denied
```

Acquisition failed on this attempt. The client transcript does not establish whether the server received the broadcasts or sent a reply. DNS and reachability were still untested at that point.

## Follow-up from both guest consoles

Server lab0 was UP with LOWER_UP and 172.31.250.10/24. The Kea unit reported failed. At 15:29:45 UTC process 2100 reported DHCP4_CONFIG_LOAD_FAIL and DHCP4_INIT_FAIL when opening /var/lib/kea/tvi-sample-leases4.csv, then exited with status 1. The earlier active observation preceded completion of initialization. The underlying file access restriction was not identified.

The client still showed PID 1373 running the previous dhclient command on lab0 with the custom lease and PID paths. Recovery was pending at this checkpoint.

## Recovery and client DHCP acquisition — PASS for the isolated segment

The operator reported DHCP4_STARTED at 15:40:46.392 on TVI-HQ-SRV01 (Kea 2.4.1, PID 2173), followed by two active unit checks. At 15:41:10 UTC the client started dhclient on lab0 (52:54:00:12:35:00). The transcript shows DISCOVER, OFFER, REQUEST and ACK. Selected client output:

```text
DHCPOFFER of 172.31.250.100 from 172.31.250.10
DHCPACK of 172.31.250.100 from 172.31.250.10 (xid=0x45a0703b)
bound to 172.31.250.100 -- renewal in 1739 seconds.
lab0             UP             172.31.250.100/24
172.31.250.0/24 dev lab0 proto kernel scope link src 172.31.250.100
```

The client lease records subnet mask 255.255.255.0, lifetime 3600 seconds, server identifier and DNS server 172.31.250.10, and domain lab.tvi.test. The lease contained no routers option. The client routing table contained only the connected subnet. The renewal time is scheduled; renewal has not yet been observed.

## Server-side lease correlation

At 15:41:10 UTC Kea logged DHCP4_LEASE_ADVERT and DHCP4_LEASE_ALLOC for 172.31.250.100, MAC 52:54:00:12:35:00 and transaction 0x45a0703b. The transaction matches the client ACK. The operator retrieved this row from /var/lib/kea/kea-leases4.csv:

```text
172.31.250.100,52:54:00:12:35:00,,3600,1796920870,1,0,0,lab-dhcp-dns-client,0,,0
```

## Client verification at 15:44 UTC

| Check | Observed result | Status |
|---|---|---|
| Resolver settings on lab0 | Current DNS Server 172.31.250.10, DNS Domain lab.tvi.test | PASS |
| IPv4 ping to 172.31.250.10 | 4 transmitted, 4 received, 0% loss, mean RTT 2.378 ms | PASS |
| A query over UDP/53 (ID 47326) | NOERROR, qr aa, tvi-hq-srv01.lab.tvi.test. 300 IN A 172.31.250.10 | PASS |
| A query over TCP/53 (ID 7399) | NOERROR, qr aa, same A record and TTL | PASS |
| missing.lab.tvi.test. over UDP/53 (ID 52437) | NXDOMAIN, qr aa, zero answers, lab.tvi.test. SOA serial 2026121001 | PASS |

All three dig commands queried 172.31.250.10 directly with +norecurse. Lease renewal, reboot recovery, multi-site services (T04) and HA (T15) were outside this run. T04 and T15 remain NOT_RUN.
