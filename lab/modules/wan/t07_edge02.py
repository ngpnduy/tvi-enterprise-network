"""Print one IOS console block for T07. No device connection or save."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / "configurations" / "policies"
SITES = {"HN": "hanoi", "DN": "danang", "HQ": "hq"}


def section(text, start, stop):
    if text.count(start) != 1 or text.count(stop) != 1:
        raise ValueError("Check N4 section markers")
    body = text.split(start, 1)[1].split(stop, 1)
    if len(body) != 2:
        raise ValueError("Unexpected N4 section order")
    return [line.strip() for line in body[0].splitlines()[1:]
            if line.strip() and not line.startswith("!")]


def block(site, stage):
    base = ROOT / SITES[site]
    name = f"TVI-{site}-EDGE02"
    prep = (base / f"{name}_1_prepare.cfg").read_text()
    apply = (base / f"{name}_2_apply.cfg").read_text()
    nat = section(prep, "! ---- NAT/PAT:", "! ---- ACL WAN:")
    wan = section(prep, "! ---- ACL WAN:", "! ---- QoS:")
    attach = section(apply, "! --- 2b.", "! --- 2c.")
    pat = section(apply, "! --- 2a.", "! --- 2b.")
    if (nat[1] != "ip access-list extended TVI-NAT-INSIDE"
            or len(nat) != 7 or pat.count("ip nat inside") != 3
            or pat.count("ip nat outside") != 1 or not pat[-1].endswith(" overload")
            or len(attach) != 5 or attach[0] != "interface GigabitEthernet0/0"
            or sum(line.startswith("permit esp ") for line in wan) != (4 if site == "HQ" else 2)):
        raise ValueError("Review changed N4 templates before deployment")
    # Fresh baseline only. Do not delete existing ACLs or clear live translations.
    commands = ["configure terminal"]
    if stage == "nat":
        commands.extend(nat[1:] + ["exit"] + pat[:-1] + ["exit", pat[-1]])
    elif stage == "prepare":
        for line in wan:
            if line.startswith("no "):
                continue
            commands.append(line)
            if line in ("deny ip any any", "deny ipv6 any any"):
                commands.append("exit")
        if commands.count("exit") != 4:
            raise ValueError("Incomplete WAN ACLs")
    elif stage == "attach":
        commands.extend(attach)
    elif stage == "detach":
        commands.extend([attach[0]] + ["no " + line for line in attach[1:]])
    elif stage == "undo-nat":
        commands.append("no " + pat[-1])
        commands.extend("no " + line if line.startswith("ip nat ") else line for line in pat[:-1])
    else:
        raise ValueError(stage)
    return "\n".join(commands + ["end", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", choices=SITES)
    parser.add_argument("stage", choices=["nat", "prepare", "attach", "detach", "undo-nat"])
    args = parser.parse_args()
    print(block(args.site, args.stage), end="")
