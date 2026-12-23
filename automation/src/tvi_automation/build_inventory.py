"""Print a scoped inventory from the TVI plan. Offline only, no connection probes."""
import argparse
import csv
import ipaddress
import re
import sys

import yaml

from tvi_automation.backup_device import BASE, load_inventory


def select(names, root=BASE):
    devices = {d["hostname"]: d for d in load_inventory(root / "inventory/inventory.yaml" if (root / "inventory/inventory.yaml").exists() else root / "inventory.yaml")}
    if names and len(set(names)) == len(names) and set(names) <= devices.keys():
        return [devices[name] for name in names]
    source_path = root.parent / "design/addressing/ip-plan.csv"
    if not source_path.is_file():
        source_path = root / "ip-plan.csv"
    with source_path.open(encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            name = row["device"]
            match = re.fullmatch(r"TVI-(HQ|HN|DN|ISPA|ISPB)-(EDGE|SPINE|LEAF|R)0[12]", name)
            if not match:
                continue
            site, role = match.groups()
            # ISP has no planned management loopback. Use HQ-facing lab IP only
            # when its owner confirms SSH on that endpoint.
            # EOS SSH is enabled in the MGMT VRF, not on the EVPN router ID.
            interface = {"R": "Gi0/0", "SPINE": "Management1", "LEAF": "Management1"}.get(role, "Loopback0")
            if row["interface"] != interface:
                continue
            if name in devices:
                raise ValueError("Ambiguous management address")
            devices[name] = dict(hostname=name, host=str(ipaddress.ip_interface(row["device_ipv4"]).ip),
                                 port=22, site=site, role="isp" if role == "R" else role.lower(),
                                 device_type="arista_eos" if role in ("LEAF", "SPINE") else "cisco_ios")
    if len(set(names)) != len(names) or not set(names) <= devices.keys():
        raise ValueError("Use distinct planned device names")
    return [devices[name] for name in names] if names else list(devices.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="Exact names, omit to list all design candidates")
    args = parser.parse_args()
    try:
        rows = select(args.names)
    except (OSError, ValueError, KeyError, yaml.YAMLError) as exc:
        parser.error(f"Invalid selection, inventory or IP plan ({type(exc).__name__})")
    print("# Planned endpoints only. Check deployed roles, management IPs and host keys before SSH.")
    yaml.safe_dump({"devices": rows}, sys.stdout, sort_keys=False)


if __name__ == "__main__":
    main()
