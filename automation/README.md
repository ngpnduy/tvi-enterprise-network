# Automation from the VS Code terminal

Run commands at the repository root with the existing Python environment.

```sh
.venv/bin/python automation/backup_device.py --device TVI-HQ-DIST01
.venv/bin/python automation/auto_provision.py --device TVI-HQ-DIST01
```

The first command captures one device. The second reads the verified HQ IOS canary and prints a change plan. The SSH username/password are entered privately. Both use inventory.yaml and verified SSH host keys. The plan run creates private before snapshots, plan.txt and summary.log under automation/backups/<run-id>. Share the plan and final status only. Raw configurations can contain credentials.

Compare the plan with the HQ VLAN catalog and approved NTP/syslog/banner policy. Keep AAA disabled. For a one-switch review, use --apply --reviewed-run RUN_ID after inspecting that plan. A different nonempty live plan requires a new review. The same reviewed run can verify a no-change repeat. Global payload approval remains separate. Verify the console recovery path beforehand. The apply run captures before/after running configuration, interface state and VLAN state. It saves only after desired-state verification when changes were issued. Repeat with --apply to collect VERIFIED_NO_CHANGE. A failed run may have changed running configuration. Inspect the snapshots and reverse only the affected lines through the console before a retry. The M3 provisioning entry point accepts only TVI-HQ-DIST01. [DN intra-site SSH](../tests/evidence/lan/A13_ssh_DN_2026-12-12.md) passed for all four switches. [HN intra-site SSH](../tests/evidence/lan/A13_ssh_HN_2026-12-12.md) also passed for all four switches.

[Netmiko backups from macOS](../tests/evidence/automation/Campus_backup_2026-12-12.md) passed for all 12 campus switches across HQ, HN and DN.

Raw files under backups/ and logs/ are private. Keep reviewed evidence under tests/evidence/automation/.

### Verify a switch before its first backup

Run `.venv/bin/python automation/verify_host_key.py DEVICE SHA256:...` using the inventory hostname and a fingerprint calculated independently from the trusted GNS3 console public key. The helper performs SSH key exchange without user authentication. It appends a matching new key to ~/.ssh/known_hosts and refuses conflicts. On mismatch, check the IP and active key in the console before proceeding. Keep the strict checks in backup_device.py enabled.

For a planned RSA change, keep the device console open and add `--rotate-from OLD_SHA256_FINGERPRINT` to the verification command. Supply the new console fingerprint as the positional fingerprint. Rotation requires one plain, dedicated RSA entry with the expected previous key. The helper saves a private backup next to known_hosts and replaces the file atomically. Repeating a successful run reports VERIFIED_EXISTING. Verify a fresh SSH backup before saving the switch configuration.

Run offline tests with `PYTHONPATH=automation .venv/bin/python -m unittest discover -s automation/tests -v`.

For slow remote consoles, add `--read-timeout 240` to backup_device.py to allow up to 240 seconds per show command. The default remains 90 seconds. The last READING event identifies the command in progress. Retry the affected device in a fresh run and review all three files before recording success.

For sequential backups, use `.venv/bin/python automation/backup_batch.py TVI-HN-ACC01 TVI-HQ-ACC02`. Each device prompts separately and keeps its own capture log. A device failure is recorded in the batch log and the next device still runs. The batch exits 1 if any device failed. The default read timeout is 240 seconds per command. For the T13 continuation check, use this pair only while HN-ACC01 is already stopped and HQ-ACC02 is available. Review the individual logs and successful capture before recording the result.
