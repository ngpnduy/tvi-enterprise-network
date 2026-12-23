"""Verify a private B15 campus export and compare saved IPv4 relays to N4. Offline only."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
SITES = {"HQ": "hq", "HN": "hanoi", "DN": "danang"}


def relays(config):
    vlan = None
    result = set()
    for line in config.splitlines():
        if line and not line[0].isspace():
            vlan = re.fullmatch(r"interface Vlan(\d+)", line.strip())
        helper = re.fullmatch(r"ip helper-address ([0-9.]+)", line.strip())
        if vlan and helper:
            result.add((int(vlan[1]), helper[1]))
    return result


def verify(folder, site):
    manifest = json.loads((folder / "manifest.json").read_text())
    results = {}
    for role in ("DIST01", "DIST02", "ACC01", "ACC02"):
        host = f"TVI-{site}-{role}"
        filename = host + "_startup.cfg"
        row = manifest[host]
        if row["status"] != "CAPTURED" or row["file"] != filename:
            raise ValueError(f"{host}: invalid manifest entry")
        path = folder / filename
        if path.is_symlink() or path.stat().st_mode & 0o077:
            raise ValueError(f"{host}: check private file permissions")
        raw = path.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if sha != row["sha256"]:
            raise ValueError(f"{host}: hash mismatch")
        cfg = raw.decode()
        if not cfg.rstrip().endswith("\nend") or not re.search(r"^hostname " + host + r"[ \t]*$", cfg, re.M):
            raise ValueError(f"{host}: wrong hostname or incomplete config")
        result = {"bytes": len(raw), "sha256": sha}
        if role.startswith("DIST"):
            intended = ROOT / "configurations/policies" / SITES[site] / (host + "_1_prepare.cfg")
            expected, saved = relays(intended.read_text()), relays(cfg)
            if not expected:
                raise ValueError(f"{host}: missing reference relays")
            result.update(missing=sorted(expected - saved), extra=sorted(saved - expected))
        results[host] = result
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", choices=SITES)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.folder, args.site), indent=2))
    except (KeyError, OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
