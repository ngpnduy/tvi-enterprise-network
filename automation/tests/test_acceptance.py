from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from tvi_automation.acceptance import CORE, ROOT, summarize


class AcceptanceTests(TestCase):
    def test_current_matrix_links(self):
        report = summarize(ROOT)
        self.assertEqual(report["missing_tests"], [])
        self.assertEqual(report["missing_evidence"], [])
        self.assertEqual(set().union(*report["core"].values()), CORE)

    def test_missing_evidence_duplicate_and_handoff(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            path = root / "tests/test-matrix.csv"
            path.write_text("test_id,status,evidence_path\nT01,PASS,absent\nM4-H01,BLOCKED,\n")
            result = summarize(root)
            self.assertEqual(result["missing_evidence"], ["T01"])
            self.assertEqual(result["supplementary"], {"BLOCKED": ["M4-H01"]})
            self.assertEqual(len(result["missing_tests"]), 15)
            path.write_text(path.read_text() + "T01,FAIL,absent\n")
            with self.assertRaises(ValueError):
                summarize(root)
