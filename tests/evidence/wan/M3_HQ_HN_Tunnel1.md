# HQ–HN Tunnel1 in N2-dev

With ISP-A connecting the two EDGE01 WAN ports, the operator reported 5/5 IPv4 pings between the WAN endpoints in each direction. After Tunnel1 configuration, the HQ operator reported 5/5 for both the IPv4 and IPv6 tunnel pings. HQ showed an IPv4 IKEv2 SA in READY state from 192.0.2.2/500 to 192.0.2.6/500 with AES-CBC-256, SHA256 and DH group 14. HQ counted 24 packets encapsulated/encrypted and 24 decapsulated/decrypted/verified. This verifies the HQ–HN primary tunnel. Campus route exchange and branch service reachability require separate tests.
