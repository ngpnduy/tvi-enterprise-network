#!/usr/bin/env python3
"""Make loadable copies of the intended configs by filling secret placeholders.

The committed *_intended.cfg files contain <<IKEV2_PSK>> instead of the real
IKEv2 pre-shared key.  This script reads the key from the environment variable
TVI_IKEV2_PSK (or asks with getpass) and writes filled copies to
configurations/rendered/, which is git-ignored.  The key is never printed.

    export TVI_IKEV2_PSK='...'            # shared privately inside the team
    python3 configurations/generators/render_secrets.py
"""
from __future__ import annotations

import os
import sys
from getpass import getpass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC_DIRS = ["configurations/intended/isp", "configurations/intended/hq", "configurations/intended/hanoi", "configurations/intended/danang",
            "configurations/datacenter/fabric"]
OUT = ROOT / "configurations" / "rendered"
PLACEHOLDERS = {"<<IKEV2_PSK>>": "TVI_IKEV2_PSK"}


def main() -> int:
    values = {}
    for ph, env in PLACEHOLDERS.items():
        val = os.environ.get(env) or getpass(f"{env} (input hidden): ")
        if len(val) < 16 or any(c.isspace() for c in val) or "<" in val:
            print(f"{env}: need at least 16 characters, no spaces, no '<'.", file=sys.stderr)
            return 2
        values[ph] = val
    count = 0
    for d in SRC_DIRS:
        for f in sorted((ROOT / d).glob("*_intended.cfg")):
            text = f.read_text(encoding="utf-8")
            for ph, val in values.items():
                text = text.replace(ph, val)
            if "<<" in text:
                print(f"{f.name}: unknown placeholder left, not written", file=sys.stderr)
                return 1
            dst = OUT / f.name.replace("_intended.cfg", "_rendered.cfg")
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text, encoding="utf-8")
            count += 1
    print(f"{count} rendered configs in {OUT.relative_to(ROOT)}/ (git-ignored; delete after loading)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
