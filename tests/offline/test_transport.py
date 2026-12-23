"""Console regressions: stale prompts, EXEC mode and bounded log flooding."""
import socket
import unittest
from unittest.mock import patch

from lab.tools.services_security import Console, has_dhcp_lease


class Socket:
    def __init__(self):
        self.pending = []
        self.sent = []

    def settimeout(self, timeout):
        pass

    def sendall(self, data):
        self.sent.append(data)
        if data.startswith(b"\xff"):
            return
        cmd = data.decode().strip()
        prompt = b"\nTVI-HQ-DIST01#"
        if cmd == "show ip route":
            # A late prompt from a previous Enter must not complete this show.
            self.pending.extend([prompt, socket.timeout(),
                                 b"show ip route\nROUTE_FROM_CURRENT_COMMAND\n" + prompt])
        else:
            self.pending.append(cmd.encode() + prompt)

    def recv(self, size):
        if not self.pending:
            raise socket.timeout()
        item = self.pending.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def close(self):
        pass


class Transport(unittest.TestCase):
    def test_static_or_rogue_address_is_not_a_valid_hq_lease(self):
        static = "IP/MASK : 10.20.8.4/23\nGATEWAY : 10.20.8.1\n"
        self.assertFalse(has_dhcp_lease(static))
        self.assertFalse(has_dhcp_lease(static + "DHCP SERVER : 10.20.8.99\n"))
        for server in ("10.10.2.11", "10.10.2.12"):
            self.assertTrue(has_dhcp_lease(static + f"DHCP SERVER : {server}\n"))
        self.assertFalse(has_dhcp_lease("IP/MASK : 0.0.0.0/0\nDHCP SERVER : 10.10.2.11\n"))

    def test_exec_session_and_stale_prompt(self):
        sock = Socket()
        with patch("lab.tools.services_security.socket.create_connection", return_value=sock):
            console = Console("TVI-HQ-DIST01", 5013, False, lambda text: None)
            out = console.run("show ip route")
        self.assertIn("ROUTE_FROM_CURRENT_COMMAND", out)
        commands = [item.decode().strip() for item in sock.sent if not item.startswith(b"\xff")]
        self.assertNotIn("end", commands)  # EXEC end would start DNS lookup.
        self.assertTrue(any("show clock | include TVI" in cmd for cmd in commands))
        self.assertTrue(all(item.endswith(b"\r\n") for item in sock.sent if not item.startswith(b"\xff")))

    def test_continuous_logs_cannot_extend_deadline(self):
        console = Console.__new__(Console)
        console.sock = unittest.mock.Mock()
        console.sock.recv.return_value = b"log without prompt\n"
        console.log = lambda text: None
        console.prompt = __import__("re").compile(r"never-a-prompt$")
        with patch("lab.tools.services_security.time.monotonic", side_effect=range(100)):
            out = console.read(5)
        self.assertIn("timeout", out)
        self.assertLess(console.sock.recv.call_count, 6)


if __name__ == "__main__":
    unittest.main()
