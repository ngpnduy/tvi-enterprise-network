# HQ services — Member 4 handoff v1

**State: DESIGN DRAFT, updated 10 December 2026. T04 has since passed on SRV01 for VLAN 10. The HA pair is ready in [`../n4`](../n4/README.md) and has not been deployed in the lab. That configuration replaces two choices below: Kea peers talk directly on TCP 8000 without a Control Agent, and IPv6 DNS uses stateless DHCPv6 instead of RDNSS.** The server allocation and management IPv4 prefixes supplied by the host owner are now recorded in the canonical `design/ip-plan.csv`, owned by Member 1. Policy/platform review and runtime acceptance remain open.

## Nodes and addressing contract

Use two minimal Ubuntu Server 24.04 LTS nodes in GNS3, named `TVI-HQ-SRV01` and `TVI-HQ-SRV02`. The prepared Linux server/client use 1 vCPU and 1024 MiB RAM each. SRV02 and the HA pair remain planned; measure the actual service workload before sizing deployment. Both are in HQ SERVERS VLAN 70, on distinct static addresses. Service redundancy on one physical host does not protect against that host failing.

| Field | TVI-HQ-SRV01 | TVI-HQ-SRV02 | Source/owner |
|---|---|---|---|
| Service subnet IPv4 / IPv6 | `10.10.2.0/25` / `2001:db8:10:70::/64` | Same subnet/prefix | Supplied allocation, canonical IP plan |
| Static IPv4 / IPv6 | `10.10.2.11/25` / `2001:db8:10:70::11/64` | `10.10.2.12/25` / `2001:db8:10:70::12/64` | Distinct static host addresses |
| IPv4 / IPv6 gateway | `10.10.2.1` / `fe80::1` on the server-facing interface | Same gateways | Interface binding awaits the link map |
| Management source and path | HQ `10.10.1.0/25`, HN `10.20.1.0/25`, DN `10.30.1.0/25`; AUTO01 `10.10.1.20` | Same allowed management sources | IPv4 source prefixes supplied; path/interface pending |
| DNS name | tvi-hq-srv01.lab.tvi.test | tvi-hq-srv02.lab.tvi.test | Proposed private lab zone |
| DHCPv4 role | Kea primary | Kea hot standby | Member 4; HA hooks must be present and tested |
| DNS role | BIND9 primary | BIND9 secondary | Member 4; transfer only between exact peers |
| NTP / Syslog | chrony + rsyslog | chrony + rsyslog | Member 4 |

Source: host owner's addressing handoff in this session on 3 December. Allocation status applies to these supplied values, not to the complete design-v1 or a live service test. VLAN 70 SERVERS and VLAN 99 MANAGEMENT retain the existing project conventions.

The IPv6 default gateway `fe80::1` is link-local: keep it exactly as supplied and bind the default route to the actual server-facing interface from the link map. Do not invent a global gateway or an interface name. [RFC 4861, router discovery](https://www.rfc-editor.org/rfc/rfc4861.html#section-6.3.4).

Management prefixes/gateways, client ranges and interfaces are now present in the generated design-v1 files. They retain DRAFT review status; reconcile the exact scope/relay configuration with those canonical rows before deployment. AUTO01 is a reserved management source address; Member 5 maintains the single device inventory and records actual reachable targets there. IPv6 documentation addresses remain inside the lab.

Both service nodes are planned DHCP relay destinations, DNS endpoints, NTP endpoints and Syslog collectors. Use `10.10.2.11` and `10.10.2.12` for the initial IPv4 baseline; IPv6 endpoints are `2001:db8:10:70::11` and `2001:db8:10:70::12`, pending platform command review and later reachability tests.

## Services, ports, and availability design

| Service | Planned flow | Port/protocol | Acceptance evidence |
|---|---|---|---|
| DHCPv4 | Clients → local relay; relay → both HQ nodes | UDP 67; reply server→relay UDP 67; relay/server→client UDP 68 | Fresh lease and renewal per site with correct mask/gateway/two DNS addresses |
| Kea HA | Exact service peer 1 ↔ exact peer 2 | Planned TCP 8000 Control Agent endpoint; verify installed Kea version before configuration | Hooks loaded, lease synchronization, primary outage and recovery without duplicate leases |
| DNS | Approved Corp/Guest/IoT/Management clients → either node | UDP/TCP 53 | Query each server directly; primary outage still permits queries to secondary |
| DNS replication | Exact two service peers only | TCP 53 for AXFR/IXFR; UDP/TCP 53 for notify/lookups | Secondary zone serial matches; unauthorized zone transfer refused |
| NTP | Approved Corp/IoT/infrastructure clients → either node | UDP 123 | `chronyc sources` and device association/synchronization output |
| Syslog | Managed devices → both collectors | UDP 514 | Timestamped test message with correct device identity at each collector |
| Administration | Approved MANAGEMENT sources → service nodes | TCP 22 | SSH from authorized source succeeds; unauthorized source denied |

- DHCP: use Kea DHCP4 with the lease-commands and high-availability hooks available for the installed package version; hot standby, synchronized scopes and lease state. Do not run two independent overlapping DHCP pools. Confirm package paths and API authentication before opening the peer-only control endpoint. TCP 8000 is the planned configured listener, not an assumed package default.
- DNS: maintain static A/AAAA and required reverse records in `lab.tvi.test`; dynamic DNS updates are outside v1. Configure both DNS addresses in DHCP. Limit recursion to approved client prefixes and zone transfers to the secondary with TSIG shared privately.
- IPv6 v1: use gateway SLAAC/RA with RDNSS for both DNS addresses, subject to the Member 2 image probe. DHCPv4 does not allocate IPv6. If RDNSS is unsupported, record a blocker and agree a documented alternative before declaring automatic IPv6 DNS configuration PASS; no stateful DHCPv6/HA claim is made here.
- NTP: both nodes use approved upstream sources when available. For an isolated lab, document the chosen local clock reference; synchronized lab clocks are not evidence of accurate public UTC. Set lab presentation timezone to Asia/Ho_Chi_Minh and retain unambiguous timestamps in evidence.
- Syslog: receive on both nodes, keep logs by device, rotate logs, and filter secrets before evidence is committed. Delivery over UDP is best effort; this is not a lossless logging guarantee.
- AAA v1: local SSH administration with a tested console/local recovery route. Central RADIUS/TACACS+ is not required for tonight's baseline; do not enable AAA payload commands until fallback is demonstrated.

## DHCP scope and relay handoff

1. Member 1 allocates subnet/mask, growth capacity, VIP and real gateway addresses for each DHCP VLAN at HQ/Hanoi/Da Nang. Member 4 derives scopes only from approved rows.
2. Exclude every gateway/VIP, network device, static server, reservation and other infrastructure address. Keep the server gateway `10.10.2.1` and static servers `10.10.2.11`/`10.10.2.12` out of any future pool in that subnet; reserve AUTO01 `10.10.1.20` if an HQ management pool is later approved. No DHCP pool is inferred from the supplied server/management subnet. No scope on VLAN 999; no automatic `/24` assumption for IoT.
3. Member 4 defines identical scope IDs, ranges, lease times, options and reservations on the HA peers; record the actual choices with the deployed configuration later. For the prototype, propose a 1-hour lease and the approved site VIP as router option.
4. Member 1/2 configure relay at the correct VLAN gateways to both service addresses. Return routes to relay and client subnets must exist. Member 3 supplies WAN connectivity for real branch tests.
5. First test a server + client in a separate small project. Temporary transit routes stay outside the integrated project. Branch service acceptance waits for the actual WAN path.
6. Member 2 enables snooping/DAI only after valid leases/bindings and static-host handling are verified; use the actual link map for trust ports.

## Baseline contract for Member 5

Keep the existing `automation/payloads/baseline.yaml` keys: `status`, `ntp_servers`, `syslog_servers`, `banner`, `aaa.approved`, `aaa.commands`.

- Current `status: draft` contains both planned IPv4 NTP/Syslog endpoints, `10.10.2.11` and `10.10.2.12`, matching the supplied canonical server allocation. These are desired settings, not proof that services are running.
- IPv6 baseline commands require the image/platform probe and Member 5 adapter review first; IPv6 service reachability is tested separately. The approved IPv6 endpoint values remain in the canonical IP plan and the addressing table above.
- Member 5 reviews platform command adapters and the selected canary. Record review in the handoff checklist before changing `status` to `approved`.
- Keep `aaa.approved: false` and `commands: []` for this handoff. Credentials, enable secrets, TSIG and VPN keys remain outside Git.
- An NTP/Syslog command accepted by a device is different from a reachable, working service. Verify actual associations and collector messages during the later service milestone.

## Later runtime tests

T04: DHCP renew and DNS from each real site. T15: stop primary DHCP and primary DNS independently, acquire/renew leases and query the secondary, restore the primary, then verify synchronization and no lease conflicts. Include timestamps and observed recovery time. T08 covers positive/negative IPv4/IPv6 policy checks. NTP/Syslog require actual messages and synchronization evidence. These tests remain NOT_RUN until performed.

## Sources

- [Ubuntu DHCP guidance](https://ubuntu.com/server/docs/explanation/networking/about-dhcp/) and [BIND9 setup](https://ubuntu.com/server/docs/how-to/networking/install-dns/).
- [Kea HA reference](https://kea.readthedocs.io/en/latest/arm/hooks.html#high-availability): follow the installed version's documentation when implementing.
- [Ubuntu networking and time services](https://ubuntu.com/server/docs/how-to/networking/).
