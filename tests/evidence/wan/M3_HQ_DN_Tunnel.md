# HQ–Da Nang primary WAN in N2-dev

DN-EDGE01 reported ISP-A as its CDP neighbor on Gi0/0, with remote port Gi0/2. The operator reported 5/5 direct IPv4 and IPv6 pings, followed by 5/5 IPv4 WAN endpoint pings in each direction between HQ and DN.

On the HQ Tunnel2 to DN Tunnel1 path, the operator reported 5/5 IPv4 and IPv6 tunnel pings. DN showed the IKEv2 SA from 192.0.2.10/500 to 192.0.2.2/500 in READY state and counted 24 packets encapsulated/encrypted and 24 decapsulated/decrypted/verified. PASS for dual-stack tunnel reachability and IPsec traffic. BGP and client services remain to be tested.

HQ-EDGE01 installed the external BGP routes 10.30.0.0/16 via 10.255.1.10 (tag 65030) and 2001:db8:30::/48 via Tunnel2 from 2001:db8:ff:3::2. Both entries reported redistribution into HQ OSPF process 10. Installation on the distribution switches remains to be verified.
