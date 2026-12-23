# Campus automation

The [inventory](inventory/inventory.yaml) identifies twelve campus switches. [Payloads](payloads/) define the baseline and VLAN catalog. The tools run from a checkout so they can use the sibling design and configuration directories.

## Offline preview

From the repository root, activate the environment described in the [quick start](../README.md#quick-start).

```bash
export PYTHONPATH=automation/src
python -m tvi_automation.auto_provision --offline --all
python -m tvi_automation.acceptance
```

An offline plan uses saved configuration and cannot authorize a live run. The acceptance command checks recorded evidence. Add `--require-pass` to require every core scenario to have passed.

## Reviewed changes

Use an isolated device with console recovery. Compare its SSH fingerprint with the console before recording it in known_hosts. Supply credentials at the prompt or via a private environment. The [example](.env.example) lists the variables.

```bash
python -m tvi_automation.verify_host_key TVI-HQ-ACC02 "$FINGERPRINT"
python -m tvi_automation.auto_provision --device TVI-HQ-ACC02
```

Review the printed run ID and commands in the private backup directory. Only after reviewing the live plan, set `RUN_ID` and run

```bash
python -m tvi_automation.auto_provision --device TVI-HQ-ACC02 --apply --reviewed-run "$RUN_ID"
```

An unexpected difference stops the change. If verification fails, use the previous snapshot and console to recover. The tool does not roll back automatically.

## Batch backup and continuation

```bash
python -m tvi_automation.backup_batch TVI-HN-ACC01 TVI-HQ-ACC02
```

Each target runs separately. Check the overall exit code and per-device records. Backups and logs are local to this directory and excluded from Git.
