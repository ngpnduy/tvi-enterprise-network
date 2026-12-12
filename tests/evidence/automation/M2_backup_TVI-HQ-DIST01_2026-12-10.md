# Milestone 2: SSH backup from macOS

- Owner: Person 5
- Actual completion date: 2026-12-10 (Asia/Ho_Chi_Minh)
- Planned milestone: 2026-12-03
- Device: TVI-HQ-DIST01, 10.10.1.2:22, Cisco IOS
- Run ID: 20261209T172204_390423Z
- Result: PASS for the single-device inventory/SSH/backup milestone only.

The run log records CONNECTED, three CAPTURED events, and CAPTURE_COMPLETE.
The saved running configuration contains the expected hostname and ends with `end`.
The interface capture shows Vlan99 at 10.10.1.2, up/up.

| Output | Size (bytes) |
|---|---:|
| TVI-HQ-DIST01_running-config.txt | 9000 |
| TVI-HQ-DIST01_version.txt | 1709 |
| TVI-HQ-DIST01_ip-interface-brief.txt | 2187 |

Raw outputs remain under `automation/backups/20261209T172204_390423Z/` and the log under `automation/logs/20261209T172204_390423Z.log`, excluded from Git because configuration captures may contain credentials. Do not commit raw configurations without reviewing and redacting them.

Manual SSH screenshot: `M2_ssh_mac_TVI-HQ-DIST01_2026-12-10.png`.

Environment: Netmiko 4.8.0, Paramiko 4.0.0. The IOSv image requires legacy SSH algorithms removed in Paramiko 5; requirements constrain Paramiko to the 4.x series. Host-key verification remains enabled.

This evidence does not establish provisioning, idempotency, multi-device error handling, or completion of the full T13 acceptance test.

## Post-restart verification on 2026-12-12

Mac TCP/22 checks succeeded for all four HQ switches. Only DIST01 had a known host key at this point. Netmiko run `20261212T093033_466641Z` for TVI-HQ-DIST01 passed review. The log recorded CONNECTED, three CAPTURED events and CAPTURE_COMPLETE. The running configuration identified TVI-HQ-DIST01 and included the final end marker. The version output identified Cisco IOSv L2. Vlan99 was up/up at 10.10.1.2. All three captures and the log are excluded from Git.
