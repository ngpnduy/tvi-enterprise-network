"""Capture one Cisco IOS device over SSH without changing its configuration."""

import argparse
from datetime import datetime, timezone
from getpass import getpass
import ipaddress
import logging
import os
from pathlib import Path
import re
import sys

import yaml
from tvi_automation.run_events import event
from netmiko import ConnectHandler

BASE = Path(__file__).resolve().parents[2]
COMMANDS = {
    "running-config": "show running-config",
    "version": "show version",
    "ip-interface-brief": "show ip interface brief",
}
CLI_ERRORS = re.compile(
    r"^%\s*(?:Invalid input|Incomplete command|Ambiguous command|Authorization failed|Error|Access denied)",
    re.MULTILINE | re.IGNORECASE,
)


def load_inventory(path):
    """Validate all entries before opening any SSH sessions."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("devices"), list):
        raise ValueError("Inventory must contain a devices list.")
    if not data["devices"]:
        raise ValueError("Empty inventory")
    names, endpoints = set(), set()
    required = {"hostname", "host", "port", "device_type", "site", "role"}
    for device in data["devices"]:
        if not isinstance(device, dict) or required != device.keys():
            raise ValueError("Unexpected or missing inventory fields.")
        for field in required - {"port"}:
            if not isinstance(device[field], str) or not device[field].strip():
                raise ValueError("Device text fields must be non-empty strings.")
        name = device["hostname"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) or name.casefold() in names:
            raise ValueError("Hostnames must be unique and safe for filenames.")
        names.add(name.casefold())
        if type(device["port"]) is not int or not 1 <= device["port"] <= 65535:
            raise ValueError("SSH port must be an integer from 1 to 65535.")
        endpoint = (ipaddress.ip_address(device["host"]), device["port"])
        if endpoint in endpoints or device["device_type"] not in {"cisco_ios", "arista_eos"}:
            raise ValueError("Duplicate endpoint or unsupported platform")
        endpoints.add(endpoint)
    return data["devices"]


def load_device(path, hostname=None):
    selected = [d for d in load_inventory(path) if hostname is None or d["hostname"] == hostname]
    if len(selected) != 1:
        raise ValueError("Select one device with --device when inventory has multiple devices.")
    if selected[0]["device_type"] != "cisco_ios":
        raise ValueError("This script supports cisco_ios only.")
    return selected[0]


def connect(device, username, password):
    return ConnectHandler(
        device_type=device["device_type"], host=device["host"], port=device["port"],
        username=username, password=password, use_keys=False, allow_agent=False,
        ssh_strict=True, system_host_keys=True,
        # Prefer group14 over the older SHA-1 alternatives on this IOSv lab.
        disabled_algorithms={"kex": [
            "diffie-hellman-group1-sha1",
            "diffie-hellman-group-exchange-sha1",
        ]},
        conn_timeout=10, auth_timeout=20, banner_timeout=60,
    )


def capture(device, username, password, output_dir, logger, read_timeout=90):
    """Read state and configuration; do not provision or save device configuration."""
    with connect(device, username, password) as connection:
        if connection.find_prompt().strip() != f"{device['hostname']}#":
            raise RuntimeError("Unexpected device identity or insufficient privilege.")
        logger.info("CONNECTED device=%s", device["hostname"])
        for label, command in COMMANDS.items():
            logger.info("READING command=%s timeout_seconds=%d", command, read_timeout)
            output = connection.send_command(command, read_timeout=read_timeout)
            if not output.strip() or "--More--" in output or CLI_ERRORS.search(output):
                raise RuntimeError("Empty output or a device command error.")
            if label == "running-config":
                expected = r"^hostname\s+" + re.escape(device["hostname"]) + r"\s*$"
                if not re.search(expected, output, re.MULTILINE) or not re.search(r"^end\s*$", output, re.MULTILINE):
                    raise RuntimeError("Configuration is incomplete or identifies another device.")
            path = output_dir / f"{device['hostname']}_{label}.txt"
            if label == "running-config":
                path = output_dir / f"{device['hostname']}_{output_dir.name}_backup.cfg"
            with path.open("x", encoding="utf-8") as handle:
                handle.write(output + "\n")
            path.chmod(0o600)
            logger.info("CAPTURED command=%s file=%s", command, path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, default=BASE / "inventory/inventory.yaml")
    parser.add_argument("--device", help="Inventory hostname to capture")
    parser.add_argument("--read-timeout", type=int, default=90, metavar="SECONDS",
                        help="Time to wait for each show command (default: 90 seconds)")
    args = parser.parse_args()
    if args.read_timeout <= 0:
        parser.error("--read-timeout must be positive")
    try:
        device = load_device(args.inventory, args.device)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"Inventory validation failed ({type(exc).__name__}). Check the inventory and selected device.", file=sys.stderr)
        return 2

    os.umask(0o077)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    output_dir = BASE / "backups" / run_id
    log_dir = BASE / "logs"
    output_dir.mkdir(parents=True, exist_ok=False)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{run_id}.log"
    logger = logging.getLogger("device_backup")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.info("START device=%s run_id=%s", device["hostname"], run_id)
    event(BASE, run_id, "BACKUP", device["hostname"], "START", "connect")
    try:
        username = os.environ.get("NET_USERNAME") or input("SSH username: ").strip()
        password = os.environ.get("NET_PASSWORD") or getpass("SSH password: ")
        capture(device, username, password, output_dir, logger, read_timeout=args.read_timeout)
    except (Exception, KeyboardInterrupt) as exc:
        # Raw exceptions and CLI output may contain sensitive data; never log them.
        event(BASE, run_id, "BACKUP", device["hostname"], "FAILED", "capture", type(exc).__name__)
        logger.error("FAILED error_type=%s; output files may be partial", type(exc).__name__)
        print(f"Backup failed ({type(exc).__name__}). Do not mark this run as PASS.", file=sys.stderr)
        print("Check reachability, credentials, known_hosts, SSH compatibility and the device prompt.", file=sys.stderr)
        result = 1
    else:
        event(BASE, run_id, "BACKUP", device["hostname"], "CAPTURE_COMPLETE", "capture")
        logger.info("CAPTURE_COMPLETE device=%s", device["hostname"])
        print("Capture complete. Review saved outputs before marking the test as PASS.")
        result = 0
    finally:
        handler.close()
        logger.removeHandler(handler)
    print(f"Output directory: {output_dir}")
    print(f"Log file: {log_path}")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
