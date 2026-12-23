# TVI-INET-SRV01 (Linux/Alpine in GNS3) - ping target for T07 local breakout
# Generated from the address plan by gen_wan_dc.py.
ip addr add 203.0.113.20/28 dev eth0
ip route add default via 203.0.113.17
ip -6 addr add 2001:db8:a:100::20/64 dev eth0
ip -6 route add default via 2001:db8:a:100::1
# Optional test service: python3 -m http.server 80
