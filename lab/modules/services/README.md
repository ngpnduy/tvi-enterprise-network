# Isolated DHCPv4 and authoritative DNS sample

Use the GNS3 consoles in M4-services-ready. Start from the two Ubuntu guests with Kea and BIND installed on the server and dhclient and dig on the client. Confirm visually that lab0 on each machine connects directly to the other guest, with no Cloud, NAT or shared segment. Coordinate host use with Member 4.

## Server console — TVI-HQ-SRV01

Run the following after confirming the isolated link. Expect one IPv4 address on lab0 and a connected route. If lab0 already has a different IPv4 address, stop and check the topology and address plan.

```sh
hostname
ip -br address show lab0
sudo ip address add 172.31.250.10/24 dev lab0
ip -4 -br address show lab0
ip -4 route
```

Skip the add command if the exact address is already present. This address lasts until reboot or interface reconfiguration. The service files written below persist. After a reboot, restore the address and restart named and kea-dhcp4-server before repeating client tests.

## VS Code integrated terminal — copy the setup for the server console

From the tvi-enterprise-network repository root, run the following. The clipboard will contain one shell command that writes and runs the English setup script inside the guest.

```sh
{ echo "cat > /tmp/tvi-setup-server.sh <<'TVI_SCRIPT'"; cat lab/modules/services/setup-server.sh; echo TVI_SCRIPT; echo 'sudo bash /tmp/tvi-setup-server.sh'; } | pbcopy
```

Paste once at the server shell prompt and press Enter. Supply the Ubuntu password privately if prompted. Note the printed backup directory. Expect the zone to load, DHCP4_STARTED from the new Kea process, and both units to report active. On error, capture the message before proceeding.

```sh
date -u
sudo ss -luntp | grep -E ':(53|67)[[:space:]]'
```

Expect named on 172.31.250.10 and 127.0.0.1 for UDP and TCP 53. Stub addresses used by systemd-resolved can coexist. Kea uses lab0 and may use a raw socket. Verify DHCP with the exchange below.

## Client console — LAB-DHCP-DNS-CLIENT

Start from lab0 up with only a link-local IPv6 address and no IPv4 route. Use the packaged lease and PID paths. Record the live ACK and its time to distinguish this run from older lease entries. If another DHCP client already controls lab0, identify it before running a second client.

```sh
hostname
date -u
ip -br address show lab0
ip -4 route
pgrep -a -x dhclient
```

If a process is listed for lab0, inspect it before retrying. Otherwise run:

```sh
sudo dhclient -4 -1 -v lab0
```

If the client reports no offers, collect the server unit status, address and journal before retrying. After an ACK, continue:

```sh
sudo tail -n 40 /var/lib/dhcp/dhclient.leases
ip -4 -br address show lab0
ip -4 route
resolvectl status lab0
ping -c 4 172.31.250.10
dig @172.31.250.10 tvi-hq-srv01.lab.tvi.test. A +norecurse
dig @172.31.250.10 tvi-hq-srv01.lab.tvi.test. A +norecurse +tcp
dig @172.31.250.10 missing.lab.tvi.test. A +norecurse
```

Look for DISCOVER/OFFER/REQUEST/ACK and an address from .100 through .150 with /24. Match the bound address to the lease, server identifier and DNS option 172.31.250.10, domain lab.tvi.test and no routers option or IPv4 default route. Record resolver status separately from the advertised lease options. Direct dig queries explicitly select the server. Expect four ping replies, two NOERROR responses with the aa flag and the correct A record, then authoritative NXDOMAIN with the zone SOA.

## Server console — correlate the evidence

```sh
date -u
sudo journalctl -b -u kea-dhcp4-server -u named --since '15 minutes ago' --no-pager
sudo cat /var/lib/kea/kea-leases4.csv
```

If the package uses another default lease path, use the name in the current startup journal entry DHCPSRV_MEMFILE_DB. Capture the client transcript and matching server lease allocation, including the assigned address and client MAC. Collect immediately after the client checks. Send both outputs for review. Exclude passwords and private credentials. Record partial or failed checks individually. This sample covers a single segment. T04 (three sites) and T15 (failover) require their own tests.

## Restore the previous setup if needed

On the client, release the sample lease acquired using the packaged defaults.

```sh
sudo dhclient -4 -r lab0
```

On the server, open a root shell with `sudo -i` and change into the exact backup directory printed by setup. Then run:

```sh
test -f etc/kea/kea-dhcp4.conf && test -f etc/bind/named.conf.local && test -f etc/bind/named.conf.options || exit 1
cp -a etc/kea/kea-dhcp4.conf /etc/kea/
cp -a etc/bind/named.conf.{local,options} /etc/bind/
if test -e etc/bind/db.lab.tvi.test; then cp -a etc/bind/db.lab.tvi.test /etc/bind/; else rm -f /etc/bind/db.lab.tvi.test; fi
kea-dhcp4 -t /etc/kea/kea-dhcp4.conf && named-checkconf -z && systemctl restart named kea-dhcp4-server
```

Remove the temporary address with `ip address del 172.31.250.10/24 dev lab0` only if you added it for this run.

## Recorded evidence

[PASS — isolated DHCPv4 lease, reachability and authoritative DNS over UDP/TCP, 10 December 2026](../../../tests/evidence/services/2026-12-10-server-setup.md)
