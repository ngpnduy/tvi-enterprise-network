import io
import socket
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from lab.scripts import fetch_b13 as b13


def packet(a, b, proto, data):
    return (bytes(12) + b'\x08\x00' +
            struct.pack("!BBHHHBBH4s4s", 69, 0, len(data)+20, 0, 0, 64, proto, 0,
                        socket.inet_aton(a), socket.inet_aton(b)) + data)


def frame(vni=10110):
    inner = packet("10.10.204.11", "10.10.204.12", 1, b'\x08'+bytes(7))
    vx = struct.pack("!II", 8 << 24, vni << 8) + inner
    return packet("10.10.200.33", "10.10.200.34", 17,
                  struct.pack("!HHHH", 50000, 4789, len(vx)+8, 0) + vx)


class CaptureTest(unittest.TestCase):
    def test_filter(self):
        self.assertEqual(b13.echo(frame()), ("10.10.200.33", "10.10.200.34",
                                             "10.10.204.11", "10.10.204.12", 8))
        self.assertIsNone(b13.echo(frame(50001)))
        self.assertIsNone(b13.echo(frame()[:-5]))

    def test_fetch(self):
        data = frame()
        cap = struct.pack("<IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1)
        cap += struct.pack("<IIII", 0, 0, len(data), len(data)) + data
        with tempfile.TemporaryDirectory() as folder, patch.object(b13, "FOLDER", Path(folder)), \
                patch("builtins.input", return_value="test"), patch.object(b13, "getpass", return_value="test"), \
                patch("http.client.HTTPConnection") as http, patch("sys.stdout", new_callable=io.StringIO) as out:
            response = io.BytesIO(cap)
            response.status = 200
            http.return_value.getresponse.return_value = response
            dest = b13.download()
            self.assertEqual(dest.read_bytes(), cap)
            b13.inspect(dest)
            self.assertIn("echo request 1", out.getvalue())
            response.status, response.reason = 401, "Unauthorized"
            with self.assertRaisesRegex(ValueError, "401"):
                b13.download()
            self.assertEqual(dest.read_bytes(), cap)
