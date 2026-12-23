"""Rebuild design files outside the working tree and check campus SSID coverage."""
import csv
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

DESIGN = Path(__file__).resolve().parents[2] / "design"


class DesignOutputs(unittest.TestCase):
    def test_rebuild(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "tools").mkdir()
            (folder / "addressing").mkdir()
            (folder / "diagrams").mkdir()
            for name in ("gen_design.py", "gen_diagram.py", "gen_physical.py"):
                tool = shutil.copy(DESIGN / "tools" / name, folder / "tools")
                subprocess.run([sys.executable, tool], cwd=folder, check=True, stdout=subprocess.PIPE)
            for name in ("addressing/ip-plan.csv", "addressing/link-map.csv", "diagrams/logical-topology.drawio",
                         "diagrams/physical-topology.drawio"):
                self.assertTrue((DESIGN/name).read_text() == (folder/name).read_text(), name)
            physical = ElementTree.parse(folder / "diagrams/physical-topology.drawio")
            with (folder / "addressing/link-map.csv").open() as stream:
                links = [r["link_id"] for r in csv.DictReader(stream) if not r["link_id"].startswith("TUN-")]
            self.assertCountEqual(links, [e.get("id") for e in physical.findall(".//mxCell[@edge='1']")])

    def test_wireless_design(self):
        with (DESIGN / "addressing/ip-plan.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        with (DESIGN / "capacity/capacity-plan.csv").open() as stream:
            reserved = list(csv.DictReader(stream))
        for site, octet in (("HQ",10), ("HN",20), ("DN",30)):
            for dist in ("DIST01", "DIST02"):
                vlans = {int(r["vlan_id"]) for r in rows if r["device"] == f"TVI-{site}-{dist}"
                         and r["interface"].startswith("Vlan")}
                self.assertTrue({10,20,30,40,50,150} <= vlans)
                self.assertEqual(vlans & {151,152}, set() if site == "HQ" else {151,152})
                self.assertNotIn(98, vlans)
            ap = [r for r in reserved if r["site"] == site and r["vlan"] == "98"]
            self.assertEqual(len(ap), 1)
            self.assertEqual((ap[0]["ipv4"], ap[0]["ipv6"], ap[0]["status"]),
                             (f"10.{octet}.3.0/24", f"2001:db8:{octet}:98::/64", "DESIGN_ONLY"))
