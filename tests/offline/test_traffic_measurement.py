import socket
import struct
import unittest
import argparse

from lab.tools.tvi_traffic import dscp_values, enable_tos, report, rate_scale


class Measurement(unittest.TestCase):
    def test_rate_scale_rejects_unbounded_or_nonfinite_load(self):
        self.assertEqual(rate_scale("0.1"), 0.1)
        self.assertEqual(rate_scale("1"), 1)
        for value in ("nan", "inf", "0", "-1", "1.1", "0.001"):
            with self.assertRaises(argparse.ArgumentTypeError):
                rate_scale(value)

    def test_loss_window_throughput_and_dscp(self):
        flow = {"total": 100, "seen": set(range(80)), "delay": [1000000, 2000000],
                "jitter": 500000, "rx_bytes": 80000, "first_rx_ns": 1000000000,
                "last_rx_ns": 3000000000, "dscp": {46}}
        result = report(16384, flow)
        self.assertEqual(result["loss_pct"], 20)
        self.assertEqual(result["payload_mbps"], 0.32)
        self.assertEqual(result["receive_window_s"], 2)
        self.assertEqual(result["dscp_seen"], [46])
        self.assertEqual(result["jitter_ms"], 0.5)
        flow["last_rx_ns"] = flow["first_rx_ns"]
        self.assertIsNone(report(16384, flow)["payload_mbps"])

    def test_ipv6_traffic_class_excludes_ecn(self):
        value = (26 << 2) | 3
        self.assertEqual(dscp_values([(socket.IPPROTO_IPV6,
                                      getattr(socket, "IPV6_TCLASS", 67),
                                      struct.pack("i", value))]), {26})

    @unittest.skipUnless(hasattr(socket.socket, "recvmsg") and hasattr(socket, "IP_RECVTOS"),
                         "Requires Unix receive-side TOS metadata")
    def test_real_ipv4_dscp_on_dual_stack_receiver(self):
        try:
            receiver = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
            receiver.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
            receiver.bind(("::", 0))
        except OSError as exc:
            self.skipTest(str(exc))
        with receiver, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            receiver.settimeout(2)
            enable_tos(receiver)
            sender.setsockopt(socket.IPPROTO_IP, socket.IP_TOS, (46 << 2) | 1)
            sender.sendto(b"voice", ("127.0.0.1", receiver.getsockname()[1]))
            data, ancillary, flags, peer = receiver.recvmsg(100, 256)
            self.assertEqual(data, b"voice")
            self.assertEqual(dscp_values(ancillary), {46})
