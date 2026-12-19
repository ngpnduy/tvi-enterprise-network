# Campus automation and acceptance

## Scope and method

The operator ran Python and Netmiko from macOS against the management addresses of six distribution and six access switches across HQ, Hanoi and Da Nang. The [inventory](../../automation/inventory.yaml) defines the SSH endpoint, platform, site and role. The Mac reached VLAN 99 through the management network. These sessions test management access. They do not measure production WAN throughput.

The [provisioning tool](../../automation/auto_provision.py) validates inventory and policy, verifies the SSH host key against the local trust store, checks the privileged prompt and reads running configuration, interface status and VLANs. The operator reviews a live plan before authorizing a write. The script compares the current plan with the reviewed commands and checks the target selection and policy fingerprint. It reads the device again before saving. Any remaining changes fail verification. An apply with an empty plan captures both states without saving. A switch preview records only the initial state and plan.

Only IOS campus switches receive changes. The policy covers NTP and Syslog destinations, the MOTD banner and site-specific VLAN names. The shared policy excludes AAA. A separate lab profile for local authentication and EXEC authorization checks privileged SSH access in a fresh session before saving. On the [HQ demo](../../tests/evidence/automation/Step9_AAA_HQ_2026-12-20.md), IOS added trailing whitespace to the EXEC authorization line. The initial verification failed before saving. After the parser fix, a fresh SSH session verified privilege 15. The operator saved manually and confirmed the startup configuration. The final preview proposed no changes. Router and EOS paths are read-only and were tested with mocks. A failed operation records its stage and exception type. Recovery requires inspecting the live configuration and the private backup before reversing affected commands.

## Results

| Site | Switches reached | Switches saved on 19 December | Commands sent | Zero-change repeats |
|---|---:|---:|---:|---:|
| HQ | 4 | 3 | 15 | 4 |
| Hanoi | 4 | 4 | 20 | 4 |
| Da Nang | 4 | 4 | 20 | 4 |

[T12](../../tests/evidence/automation/T12_2026-12-19.md) passed. HQ-DIST01 already met the target after the [earlier pilot](../../tests/evidence/automation/M3_HQ_canary.md). Each of the remaining 11 switches received two NTP destinations, two Syslog destinations and a banner. The Da Nang attempt that timed out reached no configuration step. After management access recovered, the operator reused the reviewed plan. All 12 switches required zero changes on the repeat. VLAN 99 was up in all 60 snapshots. The four standard VLANs already existed. In a separate [HQ test](../../tests/evidence/automation/Step9_VLAN_HQ_2026-12-20.md), the script created and saved VLAN 998 on ACC02. After one timeout in the final capture, the retry completed with zero changes and before/after captures on all four HQ switches. Configured destinations alone do not demonstrate server availability.

[T13](../../tests/evidence/automation/T13_batch_2026-12-12.md) passed. After HN-ACC01 timed out, the same batch captured HQ-ACC02 successfully and retained the failure in its exit status. Authentication rejection and secret handling were tested with simulated errors. Private configuration backups remain outside Git.

## Recovery and limitations

The [campus reload](../../tests/evidence/lan/T14_reload_campus_2026-12-19.md) and [archive import](../../tests/evidence/host/N2-backup-2026-12-19.json) preceded the final rollout. The restored HQ sample verified IPv4 services and an SSH listener. On the [post-T12 restore](../../tests/evidence/automation/T14_post_T12.md), all 12 switches across HQ, Hanoi and Da Nang accepted authenticated Netmiko sessions and matched the T12 running configurations and VLAN tables. HQ DHCP, DNS and IPv4 checks passed. HN-DIST01 succeeded after two connection timeouts with longer timeouts on the last attempt. The restored Hanoi access switches lacked the later T09 extension. On the [20:02 post-T09 copy](../../tests/evidence/automation/T14_DN_post_T09_2026-12-19.md), each site produced four successful Netmiko previews. HN-ACC01 required manual RSA key generation before SSH worked. HN-PC20 could not reach its gateway with its restored MAC. The three previews recorded 30 events in automation.log and verified the campus baseline. They did not exercise fleet_after or the full router inventory. Owner sign-off remains pending. T14 remains blocked. The separate IPv6 gateway failure remains recorded under T03. The [test matrix](../../tests/test-matrix.csv) tracks the remaining work.
