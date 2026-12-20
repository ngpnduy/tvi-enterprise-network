# Campus automation from the VS Code terminal

Use the repository root on macOS. With a new environment, run `python3 -m venv .venv` and `.venv/bin/python -m pip install -r automation/requirements.txt`.

## Offline checks

```sh
PYTHONPATH=automation .venv/bin/python -m unittest discover -s automation/tests -v
.venv/bin/python automation/auto_provision.py --offline --all
.venv/bin/python automation/acceptance.py
```

The offline audit reads the sanitized startup exports. It compares configured VLAN names and baseline lines. It cannot check operational VLAN state, connectivity, credentials or saved changes. An offline run cannot authorize an apply. See [offline evidence](../tests/evidence/automation/N5_offline_2026-12-18.md).

The acceptance report separates T01–T16 from handoff rows. Exit 2 flags missing test IDs or missing/empty evidence for recorded PASS and FAIL rows. Exit 0 indicates structural completeness only. Add `--require-pass` to return 1 when any assignment row is still open or failed. Owners must review the evidence contents.

## Live review

Use the approved management network and keep GNS3 console access available. Use a privileged local account, with credentials entered once per run or supplied privately via NET_USERNAME and NET_PASSWORD. All targets in a run use that account. Never put credentials in YAML or command arguments.

```sh
.venv/bin/python automation/auto_provision.py --device TVI-HQ-DIST01
.venv/bin/python automation/auto_provision.py --site HQ
```

Start with the first command. The second opens four sequential sessions. Use HN or DN only after verifying the respective WAN path. For a read-only preview of the full inventory use `--all`. The default show timeout is 240 seconds per command. The live switch checks require the expected privileged prompt, matching hostname, VLAN 99 up/up at its inventory IP and a readable VLAN table. IOS routers and Arista EOS devices in a custom inventory receive only `show running-config` and `show ip interface brief` before and after. EOS support is mock-tested only. Standalone backup_device.py remains IOS-only.

All three sites use VLANs 10, 20, 30, 40, 50, 60, 99, 150 and 999. HQ also uses 70 and both branches add 151 and 152. Only campus IOS access and distribution switches are eligible for configuration. The planner adds missing NTP and logging destinations, updates MOTD and creates or renames listed VLANs. The default profile leaves AAA, trunks, SSH, gateway roles and additional entries unchanged. Check the draft payloads with the owners, especially the second service address 10.10.2.12.

## Step 9 additions

Read the [isolated lab procedure](../tests/procedures/N5_Step9.md) before testing changes. See [offline results](../tests/evidence/automation/Step9_offline_2026-12-19.md). Generate a fresh preview after upgrading. Earlier run IDs are deliberately incompatible.

- `logs/automation.log` contains one JSON object per line, including UTC time, run ID, mode, device, stage, status, change count and exception class. Single-device and batch child backups share this log. Raw exception text and configuration output stay out of it. Private snapshots use `<hostname>_<run-id>_backup.cfg`, including new standalone IOS backups.
- `build_inventory.py` prints design candidates offline. EOS candidates use Management1 in the MGMT VRF (10.10.1.13–16), EDGE uses Loopback0 and ISP uses the HQ-facing Gi0/0. The isolated two-leaf lab has no management uplink. Use its consoles. The checked-in inventory remains the 12 verified campus endpoints. Confirm any additional endpoint and use the same `--inventory FILE` with both verify_host_key.py and auto_provision.py.
- `--fleet` captures running configuration and interface summaries across the entire selected inventory, including read-only routers and EOS. The preview captures fleet_before. A reviewed apply repeats fleet_before, then runs the device/site workflow, then captures fleet_after. A failed pre-capture blocks all writes. A failed post-capture returns exit 1 even if a switch already saved. Check the top-level result and both phase maps in summary.json. Counts cover the selected device/site only. The flag increases SSH sessions and assumes one account across the inventory.
- `--vlan-demo` and `--aaa-local` are separate single-switch lab exercises. Each requires a matching live preview and a clean baseline. Local AAA is opt-in and supports local login and EXEC authorization only. No accounting collector is configured. The shared YAML remains disabled for arbitrary AAA commands.

## Reviewed changes

Inspect each plan, confirm no unrelated pending running changes and confirm the change window. Saving writes the entire running configuration. Replace RUN_ID with a successful live preview for the identical selection. Use a single device first.

```sh
.venv/bin/python automation/auto_provision.py --device TVI-HQ-DIST01 --apply --reviewed-run RUN_ID
```

For site rollout use `--site HQ` in both preview and apply, with the new site run ID. A failed preview requires a new plan. A changed inventory selection, payload or nonempty live command list requires review again. A repeat with no changes takes both snapshots and returns VERIFIED_NO_CHANGE without saving. A changed switch must pass the second comparison and acknowledge save before VERIFIED_SAVED. Old M3 IDs use a different format and require a fresh preview.

Inspect `automation/backups/<run-id>/summary.json`, `summary.log` and each device directory. Live previews store before snapshots and plan.txt for switches. Apply stores before and after snapshots. Raw files can contain secrets. Share only sanitized evidence. A device failure returns exit 1 after trying the remaining targets. Ctrl+C interrupts the run and skips remaining devices. Invalid input returns 2.

If a write or verification fails, check the device stage and inspect the running and startup state through the console. Compare with the before snapshot, undo only the affected commands, verify service and obtain a fresh preview. Never assume a failed save or a no-change repeat proves persistence. No automatic rollback is performed.

[Netmiko backups from macOS](../tests/evidence/automation/Campus_backup_2026-12-12.md) passed for all 12 campus switches across HQ, HN and DN.

Raw files under backups/ and logs/ are private. Keep reviewed evidence under tests/evidence/automation/.

### Verify a switch before its first backup

Run `.venv/bin/python automation/verify_host_key.py DEVICE SHA256:...` using the inventory hostname and a fingerprint calculated independently from the trusted GNS3 console public key. The helper performs SSH key exchange without user authentication. It appends a matching new key to ~/.ssh/known_hosts and refuses conflicts. On mismatch, check the IP and active key in the console before proceeding. Keep the strict checks in backup_device.py enabled.

For a planned RSA change, keep the device console open and add `--rotate-from OLD_SHA256_FINGERPRINT` to the verification command. Supply the new console fingerprint as the positional fingerprint. Rotation requires one plain, dedicated RSA entry with the expected previous key. The helper saves a private backup next to known_hosts and replaces the file atomically. Repeating a successful run reports VERIFIED_EXISTING. Verify a fresh SSH backup before saving the switch configuration.

Run offline tests with `PYTHONPATH=automation .venv/bin/python -m unittest discover -s automation/tests -v`.

For slow remote consoles, add `--read-timeout 240` to backup_device.py to allow up to 240 seconds per show command. The default remains 90 seconds. The last READING event identifies the command in progress. Retry the affected device in a fresh run and review all three files before recording success.

## Batch backup and continuation

For sequential backups, use `.venv/bin/python automation/backup_batch.py TVI-HN-ACC01 TVI-HQ-ACC02`. Each device prompts separately and keeps its own capture log. A device failure is recorded in the batch log and the next device still runs. The batch exits 1 if any device failed. The default read timeout is 240 seconds per command. For the T13 continuation check, use this pair only while HN-ACC01 is already stopped and HQ-ACC02 is available. Review the individual logs and successful capture before recording the result.

## Release review

See the [12-switch rollout](../tests/evidence/automation/T12_2026-12-19.md), [N5 handoff](../docs/N5-handoff.md) and [restore checklist](../tests/procedures/N5_T14.md). The original December 16 exports produced 55 planned commands. After all six access exports were refreshed, the offline preview proposes 25 commands on five older distribution exports. These are historical snapshots. The live post-T12 check returned zero changes on all 12 switches. Use a live preview on the restored copy before making changes.

For a connection timeout, check the management route and TCP port 22 from the Mac. A longer show timeout does not change SSH connection timeouts. For a failed apply, inspect every device stage before retrying. A connection failure on one switch does not establish the state of the other switches.

## Check fleet evidence and assemble the Automation directory

From the repository root, check a completed campus preview without SSH. Supply the inventory used at execution. Use --device for single-switch runs. Drop --unchanged for an expected nonempty plan. The checker verifies event order, target scope, command lists, and required captures. It does not establish reachability beyond that inventory or verify service behaviour.

```sh
.venv/bin/python automation/check_fleet.py 20261219T162751_717299Z --site DN --inventory automation/backups/dn-step9.yaml --unchanged
.venv/bin/python automation/package_step9.py Automation-Step9.zip
```

On command rejection, inspect failure_capture in the device entry. A best-effort after capture runs only at the expected EXEC prompt. The original exception type and failed outcome remain recorded even if collection also fails.

The packager creates a new ZIP and refuses overwrite. Extract its Automation directory alongside the reviewed Configurations and Report directories. The package omits raw logs, device backups and private host keys. See [submission instructions](SUBMISSION.md). Regenerate after final code or policy changes.

### Saved configuration export for B15 and T14

From the repository root, preview a scope first. Use only a verified inventory and trusted SSH host keys. Select the running project, since a restored copy can reuse the same addresses.

```sh
.venv/bin/python automation/export_startup.py --device TVI-HQ-DIST01
.venv/bin/python automation/export_startup.py --device TVI-HQ-DIST01 --capture
```

Repeat --device for several nodes or select --site HQ or --all. For additional routers, generate a separate inventory with build_inventory.py and use --inventory FILE after checking addresses. Without --capture there is no SSH. The only configuration query is show startup-config. This does not save unsaved changes. Verify the hostname and final end marker, review any FAILED rows and retain the private manifest with SHA-256 hashes in automation/backups/startup-*/. Raw CLI output can include passwords, keys and platform headers. Keep it private and sanitize a separate copy before sharing. No captured file is automatically applied or included in the Step 9 archive.
