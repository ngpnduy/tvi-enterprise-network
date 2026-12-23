import base64
import io
import subprocess
import tarfile
import unittest
from configurations.generators import generate_policies


class ServerBundle(unittest.TestCase):
    def test_secondary_only(self):
        files = generate_policies.build()
        for name in ("srv01", "srv02", "traffic"):
            text = generate_policies.bundle(files, name)
            blob = base64.b64decode(text.split("\n", 1)[1].split("\nTVI_EOF")[0])
            with tarfile.open(fileobj=io.BytesIO(blob)) as archive:
                self.assertEqual("prepare-srv02.sh" in archive.getnames(), name == "srv02")
                self.assertEqual("import-srv02.sh" in archive.getnames(), name == "srv02")
                if name != "srv02":
                    continue
                self.assertIn("etc/netplan/90-tvi-hq-srv02.yaml", archive.getnames())
                subprocess.run(["bash", "-n"], input=archive.extractfile("import-srv02.sh").read(), check=True)
                script = archive.extractfile("prepare-srv02.sh").read()
                subprocess.run(["bash", "-n"], input=script, check=True)
                self.assertIn(b'$(hostname -s) == tvi-hq-srv02', script)
                self.assertNotIn(b"install.sh secrets", script)
                self.assertFalse(any(n.endswith((".pass", ".key")) for n in archive.getnames()))

    def test_local_repo_does_not_mount_iso(self):
        script = (generate_policies.ROOT / "lab/modules/services/prepare-srv02.sh").read_text()
        selection = script[script.index("case "):script.index("list=$(mktemp")]
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            index = Path(folder) / "Packages"
            selection = selection.replace("/var/local/tvi-offline-repo", folder)
            command = ['bash', '-ec', 'fail() { exit 1; }\nstat() { echo 0; }\n'
                       'mount() { exit 2; }\n' + selection, 'test', '--local']
            self.assertEqual(subprocess.run(command).returncode, 1)
            index.write_text("Package: kea-dhcp4-server\nPackage: bind9\nPackage: chrony\n")
            subprocess.run(command, check=True)
