"""Print one offline console block. No network, device writes, save or reload."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
SITES = {"HQ": "hq", "HN": "hanoi", "DN": "danang"}


def dc(device, action):
    match = re.fullmatch(r"(LEAF|DCHOST)0([12])", device)
    if not match:
        raise ValueError("Use LEAF01, LEAF02, DCHOST01 or DCHOST02")
    i = int(match[2])
    if match[1] == "DCHOST":
        if action == "config":
            return f"ip 10.10.204.{10+i}/24 10.10.204.1"
        return f"show ip\nping 10.10.204.{13-i}"
    if action == "check":
        return ("show ip ospf neighbor\nshow bgp evpn summary\nshow interfaces Vxlan1\n"
                "show bgp evpn route-type mac-ip\nshow vxlan address-table")
    path = ROOT / f"lab/modules/dc/poc-2node/TVI-HQ-{device}_poc.cfg"
    body = path.read_text()
    if f"hostname TVI-HQ-{device}\n" not in body or "neighbor POC-EVPN activate" not in body:
        raise ValueError("Sai file PoC")
    return "configure terminal\n" + body.rstrip()


def policies(device, stage):
    match = re.fullmatch(r"TVI-(HQ|HN|DN)-(EDGE|DIST)0[12]", device)
    if not match:
        raise ValueError("Provide the full EDGE or DIST hostname")
    folder = ROOT / "configurations/policies" / SITES[match[1]]
    suffix = {"prepare": "1_prepare", "rollback": "rollback"}.get(stage, "2_apply")
    text = (folder / f"{device}_{suffix}.cfg").read_text()
    if suffix == "2_apply":
        if match[2] == "EDGE" and stage in ("nat", "wan", "qos"):
            key = {"nat": "2a", "wan": "2b", "qos": "2c"}[stage]
            parts = re.split(r"^! --- 2[a-d]\. .*?$", text, flags=re.M)
            labels = re.findall(r"^! --- (2[a-d])\. ", text, re.M)
            if labels != ["2a","2b","2c","2d"]:
                raise ValueError("Check EDGE blocks")
            text = parts[1 + labels.index(key)]
        elif match[2] == "DIST" and re.fullmatch(r"Vlan[0-9]+", stage):
            blocks = re.split("^!$", text, flags=re.M)
            selected = [b for b in blocks if f"interface {stage}" in b.splitlines()]
            if len(selected) != 1 or len(re.findall("^interface ", selected[0], re.M)) != 1:
                raise ValueError("Expected one SVI")
            text = selected[0]
        else:
            raise ValueError("EDGE use nat/wan/qos, DIST use Vlan40 or SVI with ACL")
        if re.search(r"^line vty", text, re.M):
            raise ValueError("Use a separate management session for VTY changes")
    lines = [l for l in text.splitlines() if l.strip() and not l.startswith("!") and l.strip() != "end"]
    if not lines or any(l.strip().startswith(("reload", "write ", "copy ")) for l in lines):
        raise ValueError("Check input file")
    return "\n".join(["configure terminal", *lines, "end"])


def hq_vty_prepare():
    """Define management ACLs only. Bind lines manually after checking console and SSH."""
    blocks = []
    for device in ("TVI-HQ-DIST01", "TVI-HQ-DIST02"):
        prep = policies(device, "prepare")
        lines = ["configure terminal"]
        for header, last in (("ip access-list standard TVI-VTY-V4", " deny any log"),
                             ("ipv6 access-list TVI-VTY-V6", " deny ipv6 any any log")):
            matches = re.findall(rf"^{header}\n((?: (?:permit|deny) [^\n]+\n)+)", prep, re.M)
            if len(matches) != 1:
                raise ValueError(f"Check {device} {header}")
            rules = matches[0].splitlines()
            if len(rules) != 4 or rules[-1] != last:
                raise ValueError(f"Check management policy {device}")
            lines.extend([header, *rules, "exit"])
        blocks.append(lines)
    if blocks[0] != blocks[1]:
        raise ValueError("Hai DIST with ACL VTY khác nhau")
    return "\n".join([*blocks[0], "end"])


def t08_hq(stage, corp=False, voice_iot150=False):
    """Print identical console commands for both HQ switches, after B16.4."""
    devices = ("TVI-HQ-DIST01", "TVI-HQ-DIST02")
    zones = {10: "CORP", 20: "CORP", 30: "CORP"} if corp else {40: "GUEST", 50: "IOT"}
    if voice_iot150:
        zones = {60: "VOICE", 150: "IOT"}
    definitions, bindings, checks = [], [], []
    for vlan, zone in zones.items():
        for family, kind in ((4, "ip access-list extended"), (6, "ipv6 access-list")):
            name = f"TVI-{zone}-IN-V{family}"
            header = f"{kind} {name}"
            if header in definitions:
                continue
            blocks = []
            for device in devices:
                prep = policies(device, "prepare")
                matches = re.findall(rf"^{header}\n((?: (?:remark|permit|deny) [^\n]+\n)+)", prep, re.M)
                if len(matches) != 1:
                    raise ValueError(f"Check {device} {name}")
                rules = [r for r in matches[0].splitlines() if not r.startswith(" remark ")]
                last = " deny ip any any" if family == 4 else " deny ipv6 any any"
                if not rules or rules[-1] != last:
                    raise ValueError(f"Missing final deny {name}")
                blocks.append([header, *rules, "exit"])
            if blocks[0] != blocks[1]:
                raise ValueError(f"Distribution switches disagree on {name}")
            # VLAN 50 already uses the IoT ACL. Never edit it while adding VLAN 150.
            if not (voice_iot150 and vlan == 150):
                definitions.extend(blocks[0])
            show = "show ip access-lists" if family == 4 else "show ipv6 access-list"
            checks.append(f"{show} {name}")
        pair = [policies(device, f"Vlan{vlan}").splitlines()[1:-1] for device in devices]
        expected = [f"interface Vlan{vlan}", f" ip access-group TVI-{zone}-IN-V4 in",
                    f" ipv6 traffic-filter TVI-{zone}-IN-V6 in"]
        if any(block != expected for block in pair):
            raise ValueError(f"Check ACL attachment for VLAN {vlan}")
        bindings.extend([*expected, "exit"])
    if stage == "check":
        return "\n".join(["terminal length 0", "show standby brief", "show vrrp brief",
                          "show running-config | include access-group|traffic-filter", *checks])
    actions = {"prepare": definitions, "apply": bindings,
               "detach": [" no" + line if line.startswith(" ") else line for line in bindings]}
    return "\n".join(["configure terminal", *actions[stage], "end"])


def wan(device):
    if device not in ("HQ-EDGE01", "HQ-EDGE02"):
        raise ValueError("Use HQ-EDGE01 or HQ-EDGE02")
    i = int(device[-1])
    return "\n".join(["terminal length 0"] + [
        cmd for n in (i, i+2) for cmd in (
            f"show ip bgp neighbors 10.255.1.{4*n-2} advertised-routes",
            f"show bgp ipv6 unicast neighbors 2001:DB8:FF:{n}::2 advertised-routes")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="module", required=True)
    for name in ("dc", "wan", "policies"):
        p = sub.add_parser(name)
        p.add_argument("device")
        if name == "dc":
            p.add_argument("action", choices=["config", "check"])
        if name == "policies":
            p.add_argument("stage")
    hq = sub.add_parser("t08-hq")
    hq.add_argument("stage", choices=["prepare", "apply", "detach", "check"])
    scope = hq.add_mutually_exclusive_group()
    scope.add_argument("--voice-iot150", action="store_true", help="Create Voice ACL and reuse the IoT ACL for VLAN 150")
    scope.add_argument("--corp", action="store_true", help="VLANs 10/20/30 only, preserve VTY")
    sub.add_parser("hq-vty-prepare")
    args = vars(parser.parse_args())
    fn = {"dc": dc, "wan": wan, "policies": policies, "t08-hq": t08_hq, "hq-vty-prepare": hq_vty_prepare}[args.pop("module")]
    try:
        print(fn(**args))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
