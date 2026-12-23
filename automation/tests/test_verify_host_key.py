import contextlib
import io
from pathlib import Path
import tempfile
import unittest

import paramiko
from tvi_automation.verify_host_key import record


class RotationTests(unittest.TestCase):
    host = "10.10.1.12"

    @classmethod
    def setUpClass(cls):
        cls.old = paramiko.RSAKey.generate(1024)
        cls.new = paramiko.RSAKey.generate(2048)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "known_hosts"
        self.other = b"# other host\n10.10.1.2 ssh-rsa " + self.old.get_base64().encode() + b"\n"
        self.line = f"{self.host} ssh-rsa {self.old.get_base64()}\n".encode()
        self.path.write_bytes(self.other + self.line)

    def run_record(self, previous, expected=None):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            record(self.host, self.new, expected or self.new.fingerprint, self.path, previous)
        return out.getvalue()

    def test_rotate_and_repeat(self):
        self.assertIn("VERIFIED_ROTATED", self.run_record(self.old.fingerprint))
        self.assertEqual(self.path.read_bytes(), self.other + self.line.replace(
            self.old.get_base64().encode(), self.new.get_base64().encode()))
        self.assertIn("VERIFIED_EXISTING", self.run_record(self.old.fingerprint))
        backup, = self.path.parent.glob("known_hosts.backup-*")
        self.assertEqual(backup.read_bytes(), self.other + self.line)
        for file in [backup, self.path]:
            self.assertEqual(file.stat().st_mode & 0o777, 0o600)

    def test_refuse_unsafe_updates(self):
        for content, previous, expected in [
            (self.line, None, None), (self.line, "wrong", None),
            (self.line, self.old.fingerprint, "wrong"),
            (self.line * 2, self.old.fingerprint, None),
            (self.other, self.old.fingerprint, None),
            (self.line.replace(b"10.10.1.12", b"10.10.1.12,alias"), self.old.fingerprint, None),
        ]:
            with self.subTest(content=content[:20], previous=previous, expected=expected):
                self.path.write_bytes(content)
                with self.assertRaises(SystemExit):
                    self.run_record(previous, expected)
                self.assertEqual(self.path.read_bytes(), content)
                self.assertFalse(list(self.path.parent.glob("known_hosts.backup-*")))
