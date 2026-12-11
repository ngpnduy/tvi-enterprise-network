"""Print a campus OSPF overlay, DHCP relay overlay, or staged Kea configuration."""
import argparse
import csv
import ipaddress
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
with (ROOT / "design/ip-plan.csv").open() as source:
    PLAN = list(csv.DictReader(source))

PROCESSES = {"HQ": 10, "HN": 20, "DN": 30}
NODES = [f"TVI-{site}-{role}" for site in PROCESSES
         for role in ("DIST01", "DIST02", "EDGE01", "EDGE02")]


def ospf(node, dist_pair=False):
    rows = [r for r in PLAN if r["device"] == node]
    loop, = [r for r in rows if r["interface"] == "Loopback0"]
    process = PROCESSES[loop["site"]]
    rid = ipaddress.ip_interface(loop["device_ipv4"]).ip
    links = [r for r in rows if r["purpose"].startswith("P2P ")]
    if len(links) != 3:
        raise ValueError(f"Expected three campus transit links for {node}")
    if dist_pair:
        if "-DIST" not in node:
            raise ValueError("Select a distribution switch for the DIST pair stage")
        peer, = [r for r in links if r["purpose"] == f"P2P {loop['site']}-L3-01"]
        links = [peer]
    commands = ["configure terminal", "ip routing", "ipv6 unicast-routing"]
    # Establish routed ports before referencing them as OSPF hello interfaces.
    if "-DIST" in node:
        for r in links:
            commands.extend(["interface " + r["interface"], " no switchport", " exit"])
    for stanza in ("router ospf", "ipv6 router ospf"):
        commands.extend([f"{stanza} {process}", f" router-id {rid}", " passive-interface default"])
        commands.append(" exit")
    for r in [loop, *links, *(r for r in rows if r["interface"].startswith("Vlan") and r["device_ipv4"])]:
        commands.append("interface " + r["interface"])
        if r == loop or r in links:
            addr = ipaddress.ip_interface(r["device_ipv4"])
            commands.extend([f" ip address {addr.ip} {addr.netmask}", " ipv6 address " + r["device_ipv6"]])
        if r in links:
            commands.extend([" ip ospf network point-to-point", " ipv6 ospf network point-to-point", " no shutdown"])
        commands.extend([f" ip ospf {process} area 0", f" ipv6 ospf {process} area 0", " exit"])
    # Apply transit exceptions after the interfaces have joined both processes.
    for stanza in ("router ospf", "ipv6 router ospf"):
        commands.append(f"{stanza} {process}")
        commands.extend(f" no passive-interface {r['interface']}" for r in links)
        commands.append(" exit")
    return "\n".join([*commands, "end"])


def scopes(site=None):
    return [r for r in PLAN if r["device"].endswith("-DIST01") and r["dhcp_start"]
            and r["vlan_id"] not in {"70", "99", "999"} and (site is None or r["site"] == site)]


def kea():
    subnets = []
    for r in scopes():
        # Existing static test PCs use .11. Reserve the first ten plan pool addresses
        # during coexistence and check other static clients before deployment.
        start = ipaddress.IPv4Address(r["dhcp_start"]) + 10
        end = ipaddress.IPv4Address(r["dhcp_end"])
        network = ipaddress.ip_network(r["ipv4_subnet"])
        if not (start in network and end in network and start <= end):
            raise ValueError(f"Invalid DHCP range for {network}")
        subnets.append({"id": PROCESSES[r["site"]] * 1000 + int(r["vlan_id"]),
                        "subnet": str(network), "pools": [{"pool": f"{start} - {end}"}],
                        "option-data": [{"name": "routers", "data": r["gateway_ipv4"]}]})
    return json.dumps({"Dhcp4": {"interfaces-config": {"interfaces": ["lab0"]},
                      "lease-database": {"type": "memfile", "persist": True}, "valid-lifetime": 3600,
                      "option-data": [{"name": "domain-name-servers", "data": "10.10.2.11"},
                                      {"name": "domain-name", "data": "lab.tvi.test"}],
                      "subnet4": subnets}}, indent=2)


def relay(node):
    if "-DIST" not in node:
        raise ValueError("Select a distribution switch for DHCP relay")
    commands = ["configure terminal"]
    for r in scopes(node.split("-")[1]):
        commands.extend(["interface " + r["interface"], " ip helper-address 10.10.2.11",
                         " ip helper-address 10.10.2.12", " exit"])
    return "\n".join([*commands, "end"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="mode", required=True)
    for mode in ("ospf", "relay"):
        command = subs.add_parser(mode)
        command.add_argument("node", choices=NODES)
        if mode == "ospf":
            command.add_argument("--dist-pair", action="store_true",
                                 help="Configure the DIST peer link, loopback and passive SVIs only")
    subs.add_parser("kea")
    args = parser.parse_args()
    print(kea() if args.mode == "kea" else relay(args.node) if args.mode == "relay" else ospf(args.node, args.dist_pair))
