import base64
import io
import subprocess
import tarfile
import unittest
from configurations.generator import gen_n4


class ServerBundle(unittest.TestCase):
    def test_secondary_only(self):
        files = gen_n4.build()
        for name in ("srv01", "srv02", "traffic"):
            text = gen_n4.bundle(files, name)
            blob = base64.b64decode(text.split("\n", 1)[1].split("\nTVI_EOF")[0])
            with tarfile.open(fileobj=io.BytesIO(blob)) as archive:
                self.assertEqual("prepare-srv02.sh" in archive.getnames(), name == "srv02")
                if name != "srv02":
                    continue
                self.assertIn("etc/netplan/90-tvi-hq-srv02.yaml", archive.getnames())
                script = archive.extractfile("prepare-srv02.sh").read()
                subprocess.run(["bash", "-n"], input=script, check=True)
                self.assertIn(b'$(hostname -s) == tvi-hq-srv02', script)
                self.assertNotIn(b"install.sh secrets", script)
                self.assertFalse(any(n.endswith((".pass", ".key")) for n in archive.getnames()))
