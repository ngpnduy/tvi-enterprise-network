# Console screenshots, 23/12/2026

Project `TVI-Final-Integrated`. A script sent the commands through the GNS3 console port and printed the replies in a console window; the images are captures of that window. `console_log.txt` holds the same output as text, with the time on the lab PC.

Only the routers needed for each test were running. Tunnel1 of TVI-HN-EDGE01 was shut down twice and enabled again (`failover_hn_tunnel1.txt` and `failover_hn.png`). Nothing was saved on the devices.

`dn_guest_acl.png` and `hn_guest_internet.png` were taken later the same evening from guest PCs with temporary fixed IPv4 addresses (branch DHCP did not answer).

In `console_log.txt`, the output of `show ip bgp` on TVI-HQ-EDGE01 is cut short by the capture script. Use `show ip route bgp`, which is complete, or `hq_bgp.png`.
