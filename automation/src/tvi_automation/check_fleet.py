"""Cross-check a completed campus fleet run locally without printing CLI output."""
import argparse
import json
from pathlib import Path
import re
import sys

from tvi_automation.backup_device import BASE, load_inventory


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check(base, run_id, inventory, targets, unchanged=False):
    require(re.fullmatch(r"[0-9]{8}T[0-9]{6}_[0-9]{6}Z", run_id), "Invalid run ID")
    root = base / "backups" / run_id
    report = json.loads((root / "summary.json").read_text())
    mode = report["mode"]
    require(report["run_id"] == run_id and report["result"] == "COMPLETE"
            and mode in {"PLAN_ONLY", "APPLY"}, "Incomplete or non-live run")
    apply = mode == "APPLY"
    require(bool(targets) and set(targets) <= set(inventory)
            and set(report["devices"]) == set(targets), "Target mismatch")
    require(report["counts"] == dict(success=len(targets), failed=0, skipped=0), "Counts mismatch")
    expected = [(None, "start", "START", 0)]

    def capture(folder, name, switch=False):
        for label in ["backup.cfg", "interfaces.txt"] + (["vlans.txt"] if switch else []):
            path = folder / f"{name}_{run_id}_{label}"
            text = path.read_text()
            require(text.strip() and "--More--" not in text, "Incomplete capture")
            if label == "backup.cfg":
                require(f"hostname {name}" in text.splitlines(), "Wrong device")
            if label == "interfaces.txt":
                require(re.search(r"Interface\s+IP-Address\b", text, re.I), "Missing interface table")

    def fleet(phase):
        require(set(report[phase]) == set(inventory), "Inventory mismatch")
        for name, row in report[phase].items():
            require(row["status"] == "CAPTURE_COMPLETE", "Incomplete fleet")
            capture(root / phase / name, name)
            expected.append((name, phase, row["status"], 0))

    fleet("fleet_before")
    total = 0
    for name, row in report["devices"].items():
        commands = row["commands"]
        folder = root / name
        require(commands == (folder / "plan.txt").read_text().splitlines(), "Plan mismatch")
        status = ("VERIFIED_SAVED" if commands else "VERIFIED_NO_CHANGE") if apply else "PLAN_ONLY"
        require(row["status"] == status, "Unexpected target outcome")
        total += len(commands)
        capture(folder / "before", name, True)
        if apply:
            capture(folder / "after", name, True)
        expected.append((name, row["stage"], status, len(commands)))
    if apply:
        fleet("fleet_after")
    expected.append((None, "finish", "COMPLETE", 0))
    actual = []
    with (base / "logs/automation.log").open() as log:
        for line in log:
            event = json.loads(line)
            if event["run_id"] == run_id:
                require(event["mode"] == mode and event["error"] is None, "Event mismatch")
                actual.append(tuple(event[k] for k in ("device", "stage", "status", "changes")))
    require(actual == expected, "Event sequence mismatch")
    require(not unchanged or total == 0, "Expected zero changes")
    return dict(run_id=run_id, mode=mode, fleet=len(inventory), targets=len(targets),
                events=len(actual), changes=total)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id")
    parser.add_argument("--inventory", required=True, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--site")
    group.add_argument("--device")
    parser.add_argument("--unchanged", action="store_true")
    args = parser.parse_args()
    try:
        devices = load_inventory(args.inventory)
        names = [d["hostname"] for d in devices]
        selected = [d["hostname"] for d in devices if d["site"] == args.site
                    or d["hostname"] == args.device]
        print(json.dumps(check(BASE, args.run_id, names, selected, args.unchanged)))
    except Exception as exc:
        print("Fleet evidence check failed:", type(exc).__name__, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
