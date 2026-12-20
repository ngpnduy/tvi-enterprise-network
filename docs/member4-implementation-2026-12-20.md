# Member 4 implementation — 20 December 2026

Work in progress on `TVI-Final-Integrated` (`e4f3df65-a9d2-4bb0-b2e0-e39278559062`), based on main `64a3055`. This note records executed work, not final acceptance.

## Verified

- Before modification, exported the stopped guests without base images: 207,417,466 bytes, SHA-256 `fe2ff7c787a97f0a0942db63721dc8612b36cd110c1741baae05e9e579165c30`. Archive and device credentials remain in ignored private runtime storage.
- Added explicit outbound ESP peer rules and IPv6 ISP BGP rules to the N4 generator. Regenerated the six edge preparation files. The existing inbound restrictions remain.
- Configured the simulated Internet Ubuntu node with `203.0.113.20/28` and `2001:db8:a:100::20/64`; enabled a persistent HTTP test service on port 80.
- Deployed and **saved** NAT and WAN ACLs on HQ-EDGE01. After restart/redeployment, Guest ping reached the Internet node 5/5, TCP/80 connected 3/3, and PAT translations used `192.0.2.2`. See [HQ NAT transcript](../tests/evidence/wan/T07_HQ_NAT_2026-12-20.txt).
- HQ's automated policy checks matched expectations **23/23**, including DHCP/DNS, Corp connectivity, Guest/IoT denies in both address families, and Internet allow/deny. Relevant deny counters increased. See [HQ test transcript](../tests/evidence/security/T08_HQ_2026-12-20_223612.txt). This script result alone does not close every item of the full T08 procedure.
- Authenticated management SSH to both HQ DIST switches over IPv4 and IPv6, privilege 15. The client was the host's VLAN99 interface, **not a remote Mac**. See [management evidence](../tests/evidence/security/T08_HQ_management_2026-12-20.json).
- Saved both HQ DIST and ACC switches after the HQ tests.
- Deployed and saved ACL/relay/VTY on both HN and both DN distribution switches: each has nine IPv4 and nine IPv6 client-SVI bindings. HN-EDGE01 and DN-EDGE01 also have saved NAT/WAN/QoS configuration. These assertions do not prove traffic acceptance. See [device configuration record](../tests/evidence/security/N4_HN_DN_config_2026-12-20.json).
- Created two dedicated Ubuntu QoS test nodes, HQ-QOS01 and HN-QOS01, 512 MiB / 1 vCPU each, connected to ACC02 Gi2/1. These ports still need configuration before traffic testing. Credentials and seed images stay private.

## HN result and validation limit at session stop

The [HN internal run](../tests/evidence/security/T08_HN_internal_2026-12-20.json) recorded **19/20**, with PC10 to PC20 IPv4 failing; [raw CLI](../tests/evidence/security/T08_HN_2026-12-20_232901.txt) is retained. PC20 remained statically addressed at `10.20.8.4`; the old helper selected DHCP renewal merely because an IP existed, and incorrectly counted an existing static address as DHCP success. Do not use that run's DHCP-success flag as lease proof. Guest/IoT deny observations and IPv6/other positive observations retain their recorded scope; HN is not PASS.

The helper now selects renewal only for an existing lease from SRV01/SRV02 and validates the DHCP-server field. A regression test was added. **This final lease-validation change has not been rerun.** The 31-test Ubuntu PASS was before that final change; it is not a claim that the final tree passed all tests.

HN's QoS port preparation was attempted, but its final verification timed out. Neither probe port readiness nor T10 traffic measurement is accepted. No final post-N4 export/import was completed. Session stopped at the user's request; this document is not a live inventory of running nodes.

## Host incident and operating constraint

At **14:18:47 UTC / 21:18:47 Vietnam**, the GNS3 service hit its **4 GiB cgroup limit** while HN was being added. The kernel recorded `CONSTRAINT_MEMCG`; GNS3 restarted and closed the project. The earlier unsaved HQ edge changes were redeployed and saved afterward. The interrupted `T08_HQ_2026-12-20_221732.txt` run is not a PASS.

Set a **runtime-only** service cap of 6 GiB, high watermark 5.5 GiB, swap cap 1 GiB. CPU quota is temporarily 600% of the host's 12 logical CPUs, increased from 400% for the exclusive test session. WSL retains its approximately 8 GiB limit. This change does not guarantee enough physical memory for every module. Run modules in turns and check cgroup usage, not `free` alone. Stop idle QoS nodes while testing campus sites.

A separate interruption at **14:58:48 UTC / 21:58:48 Vietnam** was a project-close request from a remote Mac browser, not an OOM. HN preparation had not been saved. The user subsequently confirmed an exclusive work window, and configuration resumed with a three-VM HN module. Keep HQ-ACC01 running whenever host-to-device management SSH is needed: it carries MGMT-CLOUD. Console-based module preparation does not require that path.

Ubuntu uses UTC+08; Vietnam uses UTC+07. Timestamped console filenames use Ubuntu's clock. Compare UTC timestamps when correlating events.

## Remaining execution

1. Rerun HN after the DHCP-helper correction and investigate any remaining PC10-to-PC20 failure. Complete HN NAT/local-breakout evidence.
2. Run policy and NAT traffic tests at DN. Deploy the three EDGE02 preparation/application files; generating them did not deploy them. HQ-EDGE01 still needs its QoS attachment and measurement.
3. Configure the QoS test ports, run actual A/FIFO/LLQ traffic, collect policy counters and receiver metrics, and restore the intended LLQ policy.
4. Save the final device/client state, export and import a separate recovery project, compare saved configurations and record the archive checksum. N5 still supplies remote Mac verification; owners confirm acceptance.

T07, T08, T10 and T14 have **not** been promoted to whole-network PASS by this work-in-progress note.
