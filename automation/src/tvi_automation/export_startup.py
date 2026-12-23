"""Read startup configurations from an explicitly selected inventory. No device writes."""
import argparse
from datetime import datetime, timezone
from getpass import getpass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import yaml

from tvi_automation.backup_device import BASE, CLI_ERRORS, connect, load_inventory


def read_startup(device, credentials):
    name = device["hostname"]
    with connect(device, *credentials) as session:
        if session.find_prompt().strip() != name + "#":
            raise ValueError("Unexpected prompt")
        raw = session.send_command("show startup-config", read_timeout=240)
    text = raw.replace("\r", "").strip()
    if (CLI_ERRORS.search(text) or "--More--" in text or text.splitlines()[-1:] != ["end"]
            or not re.search(r"^hostname " + re.escape(name) + r"[ \t]*$", text, re.M)):
        raise ValueError("Incomplete startup or hostname mismatch")
    return (text + "\n").encode()


def export(devices, credentials, folder):
    folder.mkdir(parents=True, mode=0o700)
    rows = {}
    for device in devices:
        name = device["hostname"]
        try:
            data = read_startup(device, credentials)
            path = folder / (name + "_startup.cfg")
            with open(path, "xb", opener=lambda p, flags: os.open(p, flags, 0o600)) as stream:
                stream.write(data)
            row = dict(status="CAPTURED", file=path.name, sha256=sha256(data).hexdigest())
        except Exception as exc:
            row = dict(status="FAILED", error=type(exc).__name__)
        rows[name] = row
        print(name, row["status"], row.get("error", ""))
    (folder / "manifest.json").write_text(json.dumps(rows, indent=2) + "\n")
    return int(any(row["status"] != "CAPTURED" for row in rows.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=BASE / "inventory/inventory.yaml")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--device", action="append")
    scope.add_argument("--site")
    scope.add_argument("--all", action="store_true")
    parser.add_argument("--capture", action="store_true", help="Connect via SSH after checking the target list")
    args = parser.parse_args()
    try:
        inventory = load_inventory(args.inventory)
    except (ValueError, OSError, yaml.YAMLError):
        parser.error("Cannot read a valid inventory")
    selected = [d for d in inventory if args.all or d["site"] == args.site
                or d["hostname"] in (args.device or [])]
    if not selected or (args.device and len(args.device) != len(selected)):
        parser.error("Empty, unknown or duplicated selection")
    for d in selected:
        print(d["hostname"], d["host"], d["port"])
    if not args.capture:
        print("Preview only. No SSH sessions opened.")
        return 0
    user = os.environ.get("NET_USERNAME") or input("SSH username: ").strip()
    password = os.environ.get("NET_PASSWORD") or getpass("SSH password: ")
    if not user or not password:
        parser.error("Missing SSH credentials")
    folder = BASE / "backups" / datetime.now(timezone.utc).strftime("startup-%Y%m%dT%H%M%S_%fZ")
    print(folder)
    return export(selected, (user, password), folder)


if __name__ == "__main__":
    raise SystemExit(main())
