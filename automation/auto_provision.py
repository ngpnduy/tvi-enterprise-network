"""Audit saved exports or plan and verify reviewed campus changes over SSH."""
import argparse
from datetime import datetime, timezone
from getpass import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import sys

import yaml
from backup_device import BASE, CLI_ERRORS, connect, load_inventory
from campus_policy import SITES, eligible, offline_plan, plan, validate

# Only IOS campus switches are writable. Other supported nodes use read-only adapters.
READS = {
    "cisco_ios": ("show running-config", "show ip interface brief"),
    "arista_eos": ("show running-config", "show ip interface brief"),
}


def snapshot(conn, directory, device, stamp, timeout, switch):
    directory.mkdir()
    name = device["hostname"]
    platform = device["device_type"]
    commands = dict(zip(("backup.cfg", "interfaces.txt"), READS[platform]))
    if switch:
        commands["vlans.txt"] = "show vlan brief"
    values = {}
    for key, command in commands.items():
        value = conn.send_command(command, read_timeout=timeout)
        if not value.strip() or CLI_ERRORS.search(value) or "--More--" in value:
            raise RuntimeError("Incomplete CLI output")
        if key == "backup.cfg":
            if f"hostname {name}" not in value.splitlines():
                raise RuntimeError("Hostname mismatch")
            if platform == "cisco_ios" and not value.rstrip().endswith("\nend"):
                raise RuntimeError("Incomplete config")
        if key == "interfaces.txt" and not re.search(r"Interface\s+IP-Address\b", value, re.I):
            raise RuntimeError("Unexpected interface output")
        (directory / f"{name}_{stamp}_{key}").write_text(value + "\n")
        if key == "interfaces.txt" and switch:
            pattern = rf"^Vlan99[ \t]+{re.escape(device['host'])}[ \t]+.*\bup[ \t]+up[ \t]*$"
            if not re.search(pattern, value, re.M | re.I):
                raise RuntimeError("VLAN 99 management IP or state mismatch")
        values[key] = value
    return values["backup.cfg"], values.get("vlans.txt")


def execute(device, path, stamp, args, credentials, policy, reviewed, record):
    name = device["hostname"]
    baseline, catalog = policy
    switch = eligible(device, catalog)
    if args.offline:
        if not switch:
            return "SKIPPED"
        record["stage"] = "export"
        record["commands"] = offline_plan(device, BASE.parent, *policy)
        (path / "plan.txt").write_text("".join(c + "\n" for c in record["commands"]))
        return "OFFLINE_PLAN"
    record["stage"] = "connect"
    with connect(device, *credentials) as conn:
        if conn.find_prompt().strip() != f"{name}#":
            raise RuntimeError("Unexpected prompt")
        record["stage"] = "before"
        before = snapshot(conn, path / "before", device, stamp, args.read_timeout, switch)
        if not switch:
            record["stage"] = "after"
            snapshot(conn, path / "after", device, stamp, args.read_timeout, False)
            return "BACKUP_ONLY"
        record["stage"] = "plan"
        commands = plan(*before, *policy, device["site"])
        record["commands"] = commands
        (path / "plan.txt").write_text("".join(c + "\n" for c in commands))
        if not args.apply:
            return "PLAN_ONLY"
        record["stage"] = "review"
        if commands and reviewed[name] != commands:
            raise RuntimeError("Plan changed")
        if commands:
            record["stage"] = "apply"
            output = conn.send_config_set(commands, cmd_verify=True, read_timeout=args.read_timeout,
                                          error_pattern=r"(?m)^\s*%")
            if not output.strip() or re.search(r"^\s*%", output, re.M):
                raise RuntimeError("CLI rejected command")
        record["stage"] = "after"
        after = snapshot(conn, path / "after", device, stamp, args.read_timeout, True)
        record["stage"] = "verify"
        if plan(*after, *policy, device["site"]):
            raise RuntimeError("Verification failed")
        if not commands:
            return "VERIFIED_NO_CHANGE"
        record["stage"] = "save"
        result = conn.save_config()
        if "[OK]" not in result or re.search(r"^\s*%", result, re.M):
            raise RuntimeError("Save not confirmed")
        return "VERIFIED_SAVED"


def review(run_id, targets, fingerprint, catalog):
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}_[0-9]{6}Z", run_id):
        raise ValueError("Invalid run ID")
    previous = BASE / "backups" / run_id
    report = json.loads((previous / "summary.json").read_text())
    if (report["mode"], report["run_id"], report["fingerprint"]) != ("PLAN_ONLY", run_id, fingerprint):
        raise ValueError("Review mismatch")
    reviewed = {}
    for device in targets:
        name = device["hostname"]
        row = report["devices"][name]
        if not eligible(device, catalog):
            if row["status"] != "BACKUP_ONLY":
                raise ValueError("Missing backup")
            continue
        lines = (previous / name / "plan.txt").read_text().splitlines()
        if row["status"] != "PLAN_ONLY" or row["commands"] != lines:
            raise ValueError("Incomplete or edited plan")
        reviewed[name] = lines
    return reviewed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--device")
    target.add_argument("--site", choices=sorted(SITES))
    target.add_argument("--all", action="store_true", help="Audit or preview only")
    parser.add_argument("--inventory", type=Path, default=BASE / "inventory.yaml")
    parser.add_argument("--offline", action="store_true", help="Compare with saved campus exports, no SSH")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-run", help="Completed live PLAN_ONLY run for the same targets and policy")
    parser.add_argument("--read-timeout", type=int, default=240)
    args = parser.parse_args(argv)
    if args.apply != bool(args.reviewed_run) or (args.apply and (args.offline or args.all)):
        parser.error("Apply requires --device or --site plus --reviewed-run and a live connection")
    if args.read_timeout <= 0:
        parser.error("Timeout must be positive")
    try:
        inventory = load_inventory(args.inventory)
        targets = [d for d in inventory if args.all or d["hostname"] == args.device or d["site"] == args.site]
        if not targets:
            raise ValueError("Empty selection")
        policy = [yaml.safe_load((BASE / "payloads" / f"{key}.yaml").read_text())
                  for key in ("baseline", "vlans")]
        validate(*policy)
        for device in targets:
            eligible(device, policy[1])
        fingerprint = hashlib.sha256(json.dumps([targets, policy], sort_keys=True).encode()).hexdigest()
        reviewed = review(args.reviewed_run, targets, fingerprint, policy[1]) if args.apply else {}
    except (OSError, TypeError, KeyError, ValueError, yaml.YAMLError):
        print("Invalid inventory, selection, payload or reviewed run. Check target and plan.", file=sys.stderr)
        return 2

    os.umask(0o077)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    directory = BASE / "backups" / stamp
    directory.mkdir(parents=True)
    mode = "OFFLINE_PLAN" if args.offline else "APPLY" if args.apply else "PLAN_ONLY"
    report = {"run_id": stamp, "mode": mode, "fingerprint": fingerprint,
              "reviewed_run": args.reviewed_run, "devices": {}}
    print(mode, stamp, directory, flush=True)
    credentials = None
    if not args.offline:
        user = os.environ.get("NET_USERNAME") or input("SSH username [duy]: ").strip() or "duy"
        credentials = (user, os.environ.get("NET_PASSWORD") or getpass("SSH password: "))
    counts = {"success": 0, "failed": 0, "skipped": 0}
    interrupted = False
    with (directory / "summary.log").open("x") as log:
        for device in targets:
            name = device["hostname"]
            path = directory / name
            record = {"stage": "start"}
            report["devices"][name] = record
            try:
                if interrupted:
                    status = "SKIPPED"
                else:
                    path.mkdir()
                    status = execute(device, path, stamp, args, credentials, policy, reviewed, record)
            except (Exception, KeyboardInterrupt) as exc:
                interrupted = isinstance(exc, KeyboardInterrupt)
                status = "FAILED"
                record["error"] = type(exc).__name__
            record["status"] = status
            counts[{"FAILED": "failed", "SKIPPED": "skipped"}.get(status, "success")] += 1
            line = f"{name} {status} stage={record['stage']} changes={len(record.get('commands', []))}"
            if "error" in record:
                line += " " + record["error"]
            print(line, file=log, flush=True)
            print(line, flush=True)
            if record.get("commands"):
                print("\n".join(record["commands"]))
        print(counts, file=log)
    report["counts"] = counts
    (directory / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(counts)
    return 130 if interrupted else int(counts["failed"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
