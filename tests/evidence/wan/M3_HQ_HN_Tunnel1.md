# HQ–HN Tunnel1 in N2-dev

With ISP-A connecting the two EDGE01 WAN ports, the operator reported 5/5 IPv4 pings between the WAN endpoints in each direction. After Tunnel1 configuration, the HQ operator reported 5/5 for both the IPv4 and IPv6 tunnel pings. HQ showed an IPv4 IKEv2 SA in READY state from 192.0.2.2/500 to 192.0.2.6/500 with AES-CBC-256, SHA256 and DH group 14. HQ counted 24 packets encapsulated/encrypted and 24 decapsulated/decrypted/verified. This verifies the HQ–HN primary tunnel. Campus route exchange and branch service reachability require separate tests.

HQ reported Established eBGP sessions to HN AS 65020 over Tunnel1: IPv4 peer 10.255.1.2 (17 seconds up) and IPv6 peer 2001:db8:ff:1::2 (23 seconds up). Both summaries showed zero received prefixes and empty input/output queues. Campus aggregate exchange is pending.

Both EDGE01 routers installed the remote site's eBGP IPv4 /16 and IPv6 /48. HQ learned 10.20.0.0/16 via 10.255.1.2 and 2001:db8:20::/48 via Tunnel1 from 2001:db8:ff:1::2. HN learned 10.10.0.0/16 via 10.255.1.1 and 2001:db8:10::/48 via Tunnel1 from 2001:db8:ff:1::1. The operator reported saving the configurations. Distribution-layer propagation is the next check.

After the BGP-to-OSPF step, the operator reported 5/5 IPv4 replies from HN-DIST01 Loopback0 (10.20.0.1) to HQ-DIST01 Loopback0 (10.10.0.1), and 5/5 IPv6 replies between 2001:db8:20:ffff::1 and 2001:db8:10:ffff::1. The operator confirmed saving the configurations. Server and branch-client reachability are separate checks.
