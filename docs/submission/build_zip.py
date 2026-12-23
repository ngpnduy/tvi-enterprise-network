"""Assemble the submission ZIP. Usage: build_zip.py OUT.zip

Startup exports come from configurations/final-startup-2026-12-23.
"""
import argparse, re, sys, tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "automation"))
import package_step9  # noqa: E402

SITES = {"hq": "HQ", "hanoi": "Hanoi", "danang": "DaNang"}
EXPORTS = ROOT / "configurations/final-startup-2026-12-23"
TREES = {"configurations/dc": "Configurations/DataCentre",
         "configurations/dc-underlay-iosv": "Configurations/DataCentre_Underlay_IOSv",
         "configurations/n4/srv01": "Configurations/Servers/srv01", "configurations/n4/srv02": "Configurations/Servers/srv02",
         "design/diagrams": "design/diagrams",
         **{f"configurations/n4/{s}": f"Configurations/Policy_Modules/{n}" for s, n in SITES.items()},
         **{f"tests/evidence/{d}": f"tests/evidence/{d}" for d in
            ("automation", "dc", "lan", "offline", "ospf", "qos", "routing", "screenshots-2026-12-23", "security",
             "services", "wan")}}
SINGLE = ["design/ip-plan.csv", "design/link-map.csv", "design/capacity-plan.csv", "design/access-policy.csv",
          "design/decisions.md", "tests/test-matrix.csv", "lab/modules/lan/snmpv3.cfg"]
SECRET = re.compile(r"PRIVATE KEY-----|\$(1|5|8|9|14)\$[\w./]{4,}|^ *(?!!).*\b(secret|password) [05789] (?!<)\S+"
                    r"|pre-shared-key (?!<<)\S+", re.M)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    top = a.out.stem
    files = {"README.md": ROOT / "docs/submission/README.md",
             "Report/TVI_Technical_Explanation_Report.pdf": ROOT / "docs/report-latex/main.pdf"}
    for site, name in SITES.items():
        for p in sorted((ROOT / "configurations" / site).glob("*.cfg")):
            startup = EXPORTS / p.name.replace("_intended", "_startup")
            files[f"Configurations/{name}_Startup_Configs/{startup.name}"] = startup
            if "_intended" in p.name:
                files[f"Configurations/Intended/{p.name}"] = p
    for r in ("TVI-ISPA-R01", "TVI-ISPB-R01"):
        files[f"Configurations/ISP/{r}_startup.cfg"] = EXPORTS / f"{r}_startup.cfg"
        files[f"Configurations/Intended/{r}_intended.cfg"] = ROOT / f"configurations/isp/{r}_intended.cfg"
    for src, dst in TREES.items():
        for p in sorted((ROOT / src).rglob("*")):
            if p.is_file():
                files[f"{dst}/{p.relative_to(ROOT / src).as_posix()}"] = p
    files.update({s: ROOT / s for s in SINGLE})
    bad = [n for n, p in files.items() if p.suffix not in (".pdf", ".png", ".pcap", ".pcapng")
           and SECRET.search(p.read_text(encoding="utf-8", errors="replace"))]
    if bad:
        sys.exit("Possible secret in: " + ", ".join(bad))
    with tempfile.TemporaryDirectory() as t, ZipFile(a.out, "x", ZIP_DEFLATED) as z:
        for n, p in files.items():
            z.write(p, f"{top}/{n}")
        step9 = Path(t) / "a.zip"
        package_step9.build(step9)
        with ZipFile(step9) as s:
            for i in s.infolist():
                z.writestr(f"{top}/{i.filename}", s.read(i))
        print(len(z.namelist()), "entries")


main()
