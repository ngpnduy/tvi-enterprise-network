# TVI-INET-SRV01 (Linux/Alpine trong GNS3) - dich ping/traceroute cho T07 local breakout
# Sinh boi configurations/generator/gen_wan_dc.py tu design/ip-plan.csv + link-map.csv - khong sua tay
ip addr add 203.0.113.20/28 dev eth0
ip route add default via 203.0.113.17
ip -6 addr add 2001:db8:a:100::20/64 dev eth0
ip -6 route add default via 2001:db8:a:100::1
# Tuy chon dich vu thu: python3 -m http.server 80
