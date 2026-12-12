# HQ IOS canary — 10 December 2026

Run 20261210T160854_584269Z reached TVI-HQ-DIST01 over SSH and ended PLAN_ONLY. The private run directory contains the before snapshots and command plan. The reviewed changes set NTP and syslog destinations 10.10.2.11 and 10.10.2.12 and the MOTD "Authorized TVI lab access only." The VLAN comparison produced no commands. Scope: this device and this plan. Both live runs below completed. NTP synchronization and syslog delivery require tests at the service endpoints.

| Run (UTC) | Result | Verification |
|---|---|---|
| 20261210T161023_112285Z | VERIFIED_SAVED | Five reviewed baseline commands before apply, zero pending after apply. The script received the IOS save acknowledgement. |
| 20261210T161053_325896Z | VERIFIED_NO_CHANGE | Zero pending commands in both snapshots. The script sent no configuration commands. |

Both runs recorded running configuration, IP interface brief and VLAN table before and after. VLAN 99 was present in each interface capture. The catalog already matched, so VLAN creation or renaming was not exercised. PASS for baseline apply, save and repeatability on this single IOS switch. See the [separate T13 batch test](T13_batch_2026-12-12.md) for failure handling.
