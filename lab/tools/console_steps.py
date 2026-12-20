"""Print one offline console block. No network, device writes, save or reload."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
SITES = {"HQ": "hq", "HN": "hanoi", "DN": "danang"}


def dc(device, action):
    match = re.fullmatch(r"(LEAF|DCHOST)0([12])", device)
    if not match:
        raise ValueError("Dùng LEAF01, LEAF02, DCHOST01 hoặc DCHOST02")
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


def n4(device, stage):
    match = re.fullmatch(r"TVI-(HQ|HN|DN)-(EDGE|DIST)0[12]", device)
    if not match:
        raise ValueError("Cần hostname đầy đủ của EDGE hoặc DIST")
    folder = ROOT / "configurations/n4" / SITES[match[1]]
    suffix = {"prepare": "1_prepare", "rollback": "rollback"}.get(stage, "2_apply")
    text = (folder / f"{device}_{suffix}.cfg").read_text()
    if suffix == "2_apply":
        if match[2] == "EDGE" and stage in ("nat", "wan", "qos"):
            key = {"nat": "2a", "wan": "2b", "qos": "2c"}[stage]
            parts = re.split(r"^! --- 2[a-d]\. .*?$", text, flags=re.M)
            labels = re.findall(r"^! --- (2[a-d])\. ", text, re.M)
            if labels != ["2a","2b","2c","2d"]:
                raise ValueError("Kiểm tra lại các khối EDGE")
            text = parts[1 + labels.index(key)]
        elif match[2] == "DIST" and re.fullmatch(r"Vlan[0-9]+", stage):
            blocks = re.split("^!$", text, flags=re.M)
            selected = [b for b in blocks if f"interface {stage}" in b.splitlines()]
            if len(selected) != 1 or len(re.findall("^interface ", selected[0], re.M)) != 1:
                raise ValueError("Không tìm thấy đúng một SVI")
            text = selected[0]
        else:
            raise ValueError("EDGE dùng nat/wan/qos, DIST dùng Vlan40 hoặc SVI có ACL")
        if re.search(r"^line vty", text, re.M):
            raise ValueError("Không gắn VTY bằng tiện ích này")
    lines = [l for l in text.splitlines() if l.strip() and not l.startswith("!") and l.strip() != "end"]
    if not lines or any(l.strip().startswith(("reload", "write ", "copy ")) for l in lines):
        raise ValueError("Kiểm tra lại file đầu vào")
    return "\n".join(["configure terminal", *lines, "end"])


def wan(device):
    if device not in ("HQ-EDGE01", "HQ-EDGE02"):
        raise ValueError("Dùng HQ-EDGE01 hoặc HQ-EDGE02")
    i = int(device[-1])
    return "\n".join(["terminal length 0"] + [
        cmd for n in (i, i+2) for cmd in (
            f"show ip bgp neighbors 10.255.1.{4*n-2} advertised-routes",
            f"show bgp ipv6 unicast neighbors 2001:DB8:FF:{n}::2 advertised-routes")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="module", required=True)
    for name in ("dc", "wan", "n4"):
        p = sub.add_parser(name)
        p.add_argument("device")
        if name == "dc":
            p.add_argument("action", choices=["config", "check"])
        if name == "n4":
            p.add_argument("stage")
    args = vars(parser.parse_args())
    fn = {"dc": dc, "wan": wan, "n4": n4}[args.pop("module")]
    try:
        print(fn(**args))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
