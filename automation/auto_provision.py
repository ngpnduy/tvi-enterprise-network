"""Plan or apply the M3 baseline and VLAN catalog on the verified HQ IOS canary."""
import argparse
from datetime import datetime, timezone
from getpass import getpass
import ipaddress
import os
from pathlib import Path
import re
import sys

import yaml
from backup_device import BASE, CLI_ERRORS, connect, load_device

CANARY = "TVI-HQ-DIST01"


def plan(config, vlan_table, baseline, catalog):
    if baseline["aaa"] != {"approved": False, "commands": []}:
        raise ValueError("This canary does not change AAA")
    commands = []
    lines = set(config.splitlines())
    for field, prefix in [("ntp_servers", "ntp server"), ("syslog_servers", "logging host")]:
        for addr in baseline[field]:
            value = str(ipaddress.IPv4Address(addr))
            command = f"{prefix} {value}"
            if command not in lines and not (prefix == "logging host" and f"logging {value}" in lines):
                commands.append(command)
    banner = baseline["banner"]
    if not re.fullmatch(r"[a-zA-Z0-9 .,!?_-]{1,128}", banner):
        raise ValueError("Unsupported banner")
    # IOS shows the delimiter as a control character or the printable pair ^C.
    match = re.search(r"^banner motd (\^C|.)\s*\n?(.*?)\1\s*$", config, re.M | re.S)
    if not match or match[2].strip() != banner:
        commands.append(f"banner motd @{banner}@")
    existing = dict(re.findall(r"^\s*(\d+)\s+(\S+)\s+(?:active|act/unsup|suspended)\b", vlan_table, re.M))
    if "1" not in existing:
        raise ValueError("Unrecognized VLAN table")
    for vlan in catalog["vlans"]:
        vid, name = vlan["id"], vlan["name"]
        if type(vid) != int or not 1 <= vid <= 4094 or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", name):
            raise ValueError("Invalid VLAN definition")
        if existing.get(str(vid)) != name:
            commands.extend([f"vlan {vid}", f"name {name}", "exit"])
    return commands


def snapshot(connection, directory, hostname, stamp):
    directory.mkdir()
    result = {}
    for key, command in [("backup.cfg", "show running-config"), ("interfaces.txt", "show ip interface brief"),
                         ("vlans.txt", "show vlan brief")]:
        value = connection.send_command(command, read_timeout=90)
        if not value.strip() or CLI_ERRORS.search(value):
            raise RuntimeError("Invalid capture: " + command)
        if key == "backup.cfg" and (f"hostname {hostname}" not in value.splitlines() or "end" not in value.splitlines()):
            raise RuntimeError("Unexpected running configuration")
        (directory / f"{hostname}_{stamp}_{key}").write_text(value + "\n")
        result[key] = value
    return result["backup.cfg"], result["vlans.txt"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", required=True, choices=[CANARY])
    parser.add_argument("--apply", action="store_true", help="Apply reviewed, approved payloads and verify before saving")
    parser.add_argument("--reviewed-run", help="Apply only the commands reviewed in this device's PLAN_ONLY run")
    args = parser.parse_args()
    device = load_device(BASE / "inventory.yaml", args.device)
    baseline, catalog = [yaml.safe_load((BASE / "payloads" / f"{name}.yaml").read_text())
                         for name in ("baseline", "vlans")]
    if device["site"] != "HQ" or device["role"] not in catalog["allowed_roles"]:
        parser.error("Inventory entry is outside the HQ switch canary scope")
    reviewed = None
    if args.reviewed_run:
        if not args.apply or not re.fullmatch(r"[0-9]{8}T[0-9]{6}_[0-9]{6}Z", args.reviewed_run):
            parser.error("Supply a valid plan run ID with --apply")
        previous = BASE / "backups" / args.reviewed_run
        try:
            summary = (previous / "summary.log").read_text().splitlines()
            reviewed = (previous / "plan.txt").read_text().splitlines()
        except OSError:
            parser.error("Cannot read the reviewed run")
        if summary != [f"START {args.reviewed_run} {args.device}", "PLAN_ONLY"]:
            parser.error("The reviewed run must be a completed plan for this device")
    if args.apply and reviewed is None and any(p["status"] != "approved" for p in (baseline, catalog)):
        parser.error("Review both payloads against the plan and record approval before applying")
    os.umask(0o077)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    directory = BASE / "backups" / stamp
    directory.mkdir(parents=True)
    log = directory / "summary.log"
    log.write_text(f"START {stamp} {args.device}\n")
    print("Run directory:", directory)
    try:
        user = os.environ.get("NET_USERNAME") or input("SSH username [duy]: ").strip() or "duy"
        password = os.environ.get("NET_PASSWORD") or getpass("SSH password: ")
        with connect(device, user, password) as conn:
            if conn.find_prompt().strip() != f"{args.device}#":
                raise RuntimeError("Unexpected prompt")
            before = snapshot(conn, directory / "before", args.device, stamp)
            commands = plan(*before, baseline, catalog)
            (directory / "plan.txt").write_text("\n".join(commands) + "\n")
            print("\n".join(commands) or "No changes required")
            status = "PLAN_ONLY"
            if args.apply:
                if reviewed is not None and commands and commands != reviewed:
                    raise RuntimeError("Live plan changed since review")
                if commands:
                    output = conn.send_config_set(commands, cmd_verify=False, read_timeout=90)
                    if re.search(r"^\s*%", output, re.M):
                        raise RuntimeError("IOS rejected or warned about a configuration command")
                after = snapshot(conn, directory / "after", args.device, stamp)
                if plan(*after, baseline, catalog):
                    raise RuntimeError("Desired state verification failed")
                if commands:
                    if "[OK]" not in conn.save_config():
                        raise RuntimeError("Save acknowledgement missing")
                status = "VERIFIED_SAVED" if commands else "VERIFIED_NO_CHANGE"
    except (Exception, KeyboardInterrupt) as exc:
        status = f"FAILED {type(exc).__name__}"
        print("Review the private snapshots and current running state before retrying.", file=sys.stderr)
    with log.open("a") as handle:
        handle.write(status + "\n")
    print(status)
    return int(status.startswith("FAILED"))


if __name__ == "__main__":
    raise SystemExit(main())
