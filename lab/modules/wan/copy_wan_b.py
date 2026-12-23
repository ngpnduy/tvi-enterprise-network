"""Copy only a WAN-B deployment stage to the Mac clipboard. Never print the PSK."""
import argparse
import re
import subprocess
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[3] / "configurations"
FOLDERS = {"HQ": "hq", "HN": "hanoi", "DN": "danang"}


def stage(site, branch):
    device = f"TVI-{site}-EDGE02"
    template = (CONFIG / "intended" / FOLDERS[site] / f"{device}_intended.cfg").read_text()
    number = 2 if site == "HQ" and branch == "DN" else 1
    tunnel = template.split(f"\ninterface Tunnel{number}\n")[1].split("\n!")[0]
    routes = [line for line in template.splitlines()
              if line.startswith("ip route ") and line.endswith(f" name UNDERLAY-TUN-HQ{branch}-B")]
    if len(routes) != 1 or f" tunnel destination {routes[0].split()[2]}\n" not in tunnel:
        raise ValueError("Underlay route and tunnel do not match")
    commands = ["configure terminal"]
    if (site, branch) != ("HQ", "HN"):
        # The first HQ stage defines both peer entries. Later add only Tunnel1.
        rendered = (CONFIG / "rendered" / f"{device}_rendered.cfg").read_text()
        keys = re.findall(r"^ +pre-shared-key (\S+)$", rendered, re.M)
        if len(keys) != (2 if site == "HQ" else 1) or len(set(keys)) != 1 or not re.fullmatch(r"[A-Za-z0-9_.@%+=/-]{16,127}", keys[0]):
            raise ValueError("Check private rendered PSK locally")
        crypto = template[template.index("crypto ikev2 proposal "):template.index("interface Loopback0")]
        for line in crypto.splitlines():
            if line.strip() == "!":
                commands.append(" " * (len(line)-1) + "exit")
            elif line.strip():
                commands.append(line.replace("<<IKEV2_PSK>>", keys[0]))
    commands.extend([routes[0], f"interface Tunnel{number}", tunnel, "end"])
    return "\n".join(commands) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["HQ-DN", "DN", "HQ-HN", "HN"])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = stage(args.stage.split("-")[0], args.stage[-2:])
    if not args.check:
        subprocess.run(["pbcopy"], input=text, text=True, check=True)
    print(args.stage, "checked" if args.check else "copied")
