import json
from pathlib import Path
import re
import unittest

from lab.tools.compare_qos import compare

ROOT = Path(__file__).resolve().parents[2]


class EvidenceTest(unittest.TestCase):
    def test_hq_exports(self):
        capture = ROOT / "tests/evidence/wan/T06_B12_3_advertised_2026-12-20.txt"
        observed = {}
        for block in capture.read_text().strip().split("\n\n")[1:]:
            lines = block.splitlines()
            key = lines[0].split("#")[0], lines[0].split()[-2]
            self.assertNotIn(key, observed)
            self.assertEqual(lines[-1], "Total number of prefixes 2")
            self.assertEqual(len(lines[2:-1]), 2)
            observed[key] = {line.split()[1] for line in lines[2:-1]}
        expected = {}
        for host in ("TVI-HQ-EDGE01", "TVI-HQ-EDGE02"):
            cfg = (ROOT / f"configurations/intended/hq/{host}_intended.cfg").read_text()
            for peer, policy in re.findall(r"neighbor (\S+) prefix-list (PL-TVI-EXCEPT-\S+) out", cfg):
                prefixes = re.findall(r"prefix-list " + policy + r" seq \d+ permit (\S+)", cfg)
                self.assertEqual(len(prefixes), 2)
                expected[host, peer] = set(prefixes)
        self.assertEqual(len(expected), 8)
        self.assertEqual(observed, expected)

    def test_qos(self):
        lines = [json.dumps(dict(run=i, port=p, sent=100, received=0 if i == 2 and p == 16384 else 100,
                                 jitter_ms=1, extra_delay_avg_ms=5))
                 for i in (1, 2, 3) for p in (16384, 16385, 16386, 5004, 5201)
                 if i != 1 or p != 5201]
        data = compare(lines)
        self.assertEqual(data["B_FIFO"]["voice"]["loss_pct"], 33.333)
        self.assertIsNone(data["B_FIFO"]["voice"]["mean_flow_jitter_ms"])
        self.assertEqual(data["C_LLQ"]["voice"]["mean_flow_extra_delay_avg_ms"], 5)
        for bad in (lines[:-1], lines + lines[:1], lines[:4]):
            with self.assertRaises(ValueError):
                compare(bad)
