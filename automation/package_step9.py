"""Build only the Automation component, using an explicit source allowlist."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

SOURCE = Path(__file__).resolve().parent
FILES = (
    "inventory.yaml", "requirements.txt", "auto_provision.py", "backup_device.py",
    "backup_batch.py", "export_startup.py", "build_inventory.py", "campus_policy.py", "check_fleet.py",
    "run_events.py", "verify_host_key.py", "payloads/baseline.yaml", "payloads/vlans.yaml",
    "SUBMISSION.md",
)


def build(destination, source=SOURCE):
    # Never walk the operator's home, backups, logs or runtime directories.
    entries = {name: source / name for name in FILES}
    entries["ip-plan.csv"] = source.parent / "design/ip-plan.csv"
    for name, path in entries.items():
        if not path.is_file() or path.resolve() != path.absolute():
            raise ValueError(f"Missing or linked source: {name}")
    with ZipFile(destination, "x", compression=ZIP_DEFLATED) as archive:
        for name, path in entries.items():
            archive.write(path, "Automation/" + ("README.md" if name == "SUBMISSION.md" else name))
        archive.writestr("Automation/backups/", b"")
        archive.writestr("Automation/logs/", b"")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New ZIP path, never overwritten")
    build(parser.parse_args().destination)
