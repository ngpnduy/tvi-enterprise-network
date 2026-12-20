# TVI Step 9 · Python and Netmiko

Run from the parent of Automation with Python 3.10 or newer. Install dependencies in a private virtual environment. The archive contains code and policy only. The script creates logs/automation.log and timestamped backups inside Automation at runtime. Protect them as private operational data.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r Automation/requirements.txt
.venv/bin/python Automation/auto_provision.py --offline --all
```

Offline mode needs sibling Configurations/{HQ,Hanoi,DaNang}_Startup_Configs folders containing the twelve matching HOSTNAME_startup.cfg exports. It checks intended lines, not live availability. The bundled inventory covers 12 IOS campus switches. ip-plan.csv contains design candidates, including devices without confirmed SSH.

## Live read-only demonstration

Use an isolated project and a verified management route. Check each SSH public key through its trusted console before enrollment with verify_host_key.py DEVICE SHA256:FINGERPRINT. Keep host keys for duplicate lab addresses in a separate trust store. Enter credentials at the prompt or supply NET_USERNAME and NET_PASSWORD privately. Use one privileged account for the selected inventory.

```sh
.venv/bin/python Automation/build_inventory.py TVI-HQ-DIST01 TVI-HQ-DIST02 TVI-HQ-ACC01 TVI-HQ-ACC02 > Automation/backups/hq.yaml
.venv/bin/python Automation/auto_provision.py --inventory Automation/backups/hq.yaml --site HQ --fleet
.venv/bin/python Automation/check_fleet.py RUN_ID --inventory Automation/backups/hq.yaml --site HQ --unchanged
```

Replace RUN_ID with the printed UTC identifier. The last check expects an already provisioned site. Review proposed changes in each plan.txt and exceptions in summary.json. A preview never writes to switches.

## Controlled provisioning

Use a disposable copy with working console recovery. Confirm no unrelated unsaved changes. The shared policy covers time servers, logging destinations, MOTD and named VLANs. Select a single device with --device TVI-HQ-ACC02 instead of --site HQ. Include --fleet for captures of every listed device. Preview first. Only repeat the exact reviewed invocation with --apply --reviewed-run RUN_ID after checking every command. Repeating the reviewed apply on a compliant device should return VERIFIED_NO_CHANGE.

For a separate VLAN exercise add --vlan-demo at preview and apply. Confirm VLAN 998 is unused, isolated from trunks and VTP propagation. For a separate local AAA exercise start from a clean clone. Verify console recovery, local privilege 15 and SSH login first. Add --aaa-local at preview and apply, plus --console-ready only on apply. The script checks a fresh SSH session before saving. This profile covers local authentication and EXEC authorization only.

A failed fleet precheck blocks writes. Review every failure before retrying. A command may have changed running configuration before failure. Keep console access and recover the disposable clone or undo only confirmed changes. There is no automatic rollback. Do not share raw captures.

For saved configurations, preview with `python3 Automation/export_startup.py --device TVI-HQ-DIST01`. Add `--capture` only after confirming the target and host key. This reads show startup-config, checks the hostname and end marker, and stores private CLI output plus a SHA-256 manifest under Automation/backups/. Review failures and redact secrets before sharing. The tool never saves running changes. EOS management addresses come from Management1 in the MGMT VRF.
