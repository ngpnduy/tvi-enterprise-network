"""Run sequential read-only backups, retaining per-device failures."""
import argparse
from datetime import datetime, timezone
import os
import subprocess
import sys

from tvi_automation.backup_device import BASE, load_device


def run_batch(names, timeout, log):
    failed = []
    for name in names:
        print(f"===== {name} =====", flush=True)
        result = subprocess.run([sys.executable, "-m", "tvi_automation.backup_device",
                                 "--device", name, "--read-timeout", str(timeout)])
        if result.returncode < 0:
            raise SystemExit("Backup process interrupted")
        if result.returncode:
            failed.append(name)
        status = "FAILED" if result.returncode else "CAPTURE_COMPLETE"
        line = f"{name} {status} exit={result.returncode}"
        print(line, flush=True)
        print(line, file=log, flush=True)
    return int(bool(failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("devices", nargs="+")
    parser.add_argument("--read-timeout", type=int, default=240)
    args = parser.parse_args()
    if args.read_timeout <= 0 or len(set(args.devices)) != len(args.devices):
        parser.error("Use a positive timeout and distinct device names")
    try:
        for name in args.devices:
            load_device(BASE / "inventory/inventory.yaml", name)
    except ValueError:
        parser.error("Check inventory and device names")
    os.umask(0o077)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    path = BASE / "logs" / f"batch_{stamp}.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Batch log: {path}", flush=True)
    with path.open("x", encoding="utf-8") as log:
        return run_batch(args.devices, args.read_timeout, log)


if __name__ == "__main__":
    raise SystemExit(main())
