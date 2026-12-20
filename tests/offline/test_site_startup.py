import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from lab.tools.check_site_startup import verify, relays


class SiteStartup(unittest.TestCase):
    def test_scope(self):
        text = "interface Vlan10\n ip helper-address 10.10.2.11 \n!\ninterface Gi0/1\n ip helper-address 10.10.2.12"
        self.assertEqual(relays(text), {(10, "10.10.2.11")})

    def test_verify(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            manifest = {}
            for role in ("DIST01", "DIST02", "ACC01", "ACC02"):
                host = "TVI-HQ-" + role
                path = folder / (host + "_startup.cfg")
                path.write_text(f"hostname {host}\ninterface Vlan10\n ip helper-address 10.10.2.11\nend\n")
                path.chmod(0o600)
                manifest[host] = dict(status="CAPTURED", file=path.name,
                                      sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            (folder / "manifest.json").write_text(json.dumps(manifest))
            result = verify(folder, "HQ")
            self.assertEqual(len(result["TVI-HQ-DIST01"]["missing"]), 13)
            path.write_text("changed")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                verify(folder, "HQ")
