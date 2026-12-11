# Isolated dual-stack OSPF sample

Status: independent sample PASS from user-provided execution evidence on 2026-12-10; see tests/evidence/ospf/M2_OSPF_sample_handoff.md. The revised configuration ordering has not been retested on fresh nodes.
Active project: `M4-OSPF-ready` (prepared by Person 4). Planned milestone: Person 1, 2026-12-03.
Operator: Person 5 assisting Person 1. Record the actual execution date.

## Prepared project mapping

Use the existing `M4-OSPF-ready` nodes; do not create duplicates.
- LAB-OSPF-R01 -> OSPF-R1.cfg -> IOS hostname OSPF-R1; console port 5060 at handoff.
- LAB-OSPF-R02 -> OSPF-R2.cfg -> IOS hostname OSPF-R2; console port 5062 at handoff.
The nodes are already linked Gi0/0 to Gi0/0. Open Web console from each node;
confirm current console ports in node information if direct Telnet is needed.
GNS3 display names can remain unchanged after configuring IOS hostnames.
The original M2-OSPF-Test instructions below describe an equivalent fresh lab.

## Scope and topology

Add two **fresh Cisco IOSv routers** using the host's installed router template.
Name the nodes OSPF-R1 and OSPF-R2. Connect R1 GigabitEthernet0/0 directly to
R2 GigabitEthernet0/0. Do not add a Cloud, NAT, switch, or PC.
The loopbacks are logical interfaces created by configuration, not GNS3 nodes.
Use the template's working resource settings; the host owner confirms capacity.

| Node | Interface | IPv4 | IPv6 |
|---|---|---|---|
| OSPF-R1 | Gi0/0 | 10.10.0.33/30 | 2001:db8:10:f001::1/64 |
| OSPF-R2 | Gi0/0 | 10.10.0.34/30 | 2001:db8:10:f001::2/64 |
| OSPF-R1 | Lo0 | 10.10.0.1/32 | 2001:db8:10:ffff::1/128 |
| OSPF-R2 | Lo0 | 10.10.0.2/32 | 2001:db8:10:ffff::2/128 |

These addresses reproduce HQ-L3-01 and the HQ DIST loopbacks from the canonical
IP plan. The physical port is mapped from production DIST Gi0/2 to lab router
Gi0/0. This is an isolated replica, not a change to production link-map.csv.
Never bridge it to N2-dev, MGMT-CLOUD, Tailscale, or the campus network.
Both protocols use process 10 and area 0. Router IDs use the IPv4 loopbacks.
No static routes or redistribution are needed.

## Console and configuration

1. Start R1, wait for it to boot, then start R2. Use each node's Web console.
2. If asked to enter the initial configuration dialog, answer `no`.
   Press Enter when asked to get started. If automatic installation is offered,
   decline it. Do not reset existing configured routers: these must be fresh nodes.
3. At `Router>` enter `enable`. At `Router#`, run `show ip interface brief`
   and confirm GigabitEthernet0/0 exists. Run `show version` to identify IOSv.
4. Paste OSPF-R1.cfg into R1 and OSPF-R2.cfg into R2 from privileged EXEC (`#`).
   The files include `configure terminal` and `end`; do not add prompt text.
   If `% Invalid input`, `% Incomplete command`, or another error appears,
   stop, preserve the output, and request a correction for the actual image.
5. Wait 30-60 seconds after configuring both routers. Capture the topology.
6. Run the corresponding *_verify.txt commands ONE AT A TIME on each router.
   Copy full output including prompts and commands; do not provide only a PASS claim.
7. If the first ping loses a packet while resolution/convergence completes,
   repeat it and preserve both runs. Persistent loss requires investigation.
8. After reviewing configuration and successful tests, run `copy running-config startup-config`
   on each router. At `Destination filename [startup-config]?`, press Enter.
9. Preserve outputs and screenshots, then Stop both nodes when finished.
   Closing the browser tab does not stop the routers.

On macOS, from the repository root, `pbcopy < lab/modules/ospf/OSPF-R1.cfg`
copies R1's configuration to the clipboard. Paste it into R1's Web console.
Use the analogous command for R2. The configuration files are IOS CLI text,
not Python scripts, and must not be executed in the macOS terminal.

## Expected results

- Gi0/0 and Lo0 are up/up; IPv6 addresses match the table.
- R1 sees router ID 10.10.0.2 FULL and R2 sees 10.10.0.1 FULL for both protocols.
- R1 learns 10.10.0.2/32 and 2001:db8:10:ffff::2/128 through OSPF;
  R2 learns the corresponding R1 loopbacks. Connected/local routes alone do not prove OSPF.
- IPv4 routes are normally labeled O; On the tested IOSv image, OSPFv3 intra-area IPv6 routes are labeled O; OI means inter-area.
  An IPv6 next hop beginning with FE80 is expected.
- All four loopback-sourced ping tests succeed (10/10 after convergence).
- Both processes have passive-interface default and only Gi0/0 explicitly active.
  Loopbacks are advertised without forming neighbor adjacencies on them.
- Capture save confirmations on both routers.

This proves only the independent sample. Do not mark the complete multi-site
T05 acceptance test PASS or claim campus/WAN integration from this run.

## Troubleshooting

| Symptom | Next check |
|---|---|
| Gi0/0 administratively down | Confirm the configuration includes no shutdown |
| Gi0/0 down/down | Cable endpoints and other router's power/state |
| No FULL neighbor | Both configs, same area, same subnet, Gi0/0 not passive, distinct router IDs |
| IPv4 works but IPv6 fails | ipv6 unicast-routing, interface IPv6, OSPFv3 config and neighbors |
| Ping transit works but loopback fails | OSPF routes to the remote loopback; source Loopback0 |
| CLI syntax rejected | Send show version and the exact rejected command; do not guess another syntax |
| Console blank/disconnected | Check node is started; reopen console; ask host owner if it stopped |

## Evidence handoff

Send full R1 and R2 verification output, any configuration errors, both save
confirmations, and the topology screenshot. Files are preferred for long output.
The assistant will review received output and update
`tests/evidence/ospf/M2_OSPF_sample_handoff.md` in the next conversation turn.
No background monitoring or automatic PASS is configured.
Raw text belongs in `tests/evidence/ospf/raw/`; keep actual timestamps and source names.

Reference: Cisco IOS OSPFv3 documentation:
https://www.cisco.com/c/en/us/td/docs/ios-xml/ios/iproute_ospf/configuration/15-1sg/ip6-route-ospfv3.html
