# Troubleshooting

| Symptom | First observation | Next step |
| --- | --- | --- |
| Client cannot reach its IPv4 gateway | Empty ARP table and increasing DHCP inspection drops | Compare the lease, MAC, VLAN and switch port with the snooping binding. Renew DHCP before testing NAT. |
| Internet reachable but no translation appears | Traffic sent from a router or over IPv6 | Use a corporate client, then compare the IPv4 inside address with the edge translation. |
| VRRP shows master but IPv6 fails | Compare SVI input counters on both distribution switches | Check virtual MAC learning and hop limits on each side of the switch. |
| A branch goes silent after edge loss | BGP next hop still resolves through a discard summary | Inspect both routing tables, hold timer and the alternate path. |
| SSH fails after restoring a lab | Console access works | Check the local RSA key, SSH version, source ACL and known host fingerprint. |

Use one clock for convergence measurements. Keep the original replies and record whether the fault was a link cut, administrative shutdown or complete node loss.
