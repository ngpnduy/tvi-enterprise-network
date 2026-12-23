from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tvi_automation import export_startup as mod


class StartupExport(unittest.TestCase):
    @patch("tvi_automation.export_startup.connect")
    def test_batch(self, connect):
        session = connect.return_value.__enter__.return_value
        session.find_prompt.side_effect = ["A#", "B#", "C#", "D#", "X#"]
        session.send_command.side_effect = [
            "hostname A\nprivate\nend", "hostname B", "hostname X\nend", TimeoutError("private")]
        devices = [dict(hostname=n) for n in "ABCDE"]
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()) as output:
            path = Path(tmp) / "run"
            self.assertEqual(mod.export(devices, ("user","private"), path), 1)
            self.assertEqual(len(list(path.glob("*.cfg"))), 1)
            self.assertEqual((path / "A_startup.cfg").stat().st_mode & 0o777, 0o600)
            report = (path / "manifest.json").read_text()
            self.assertNotIn("private", report + output.getvalue())
            self.assertEqual(json.loads(report)["D"]["error"], "TimeoutError")
            self.assertEqual(session.send_command.call_count, 4)
            for call in session.send_command.call_args_list:
                self.assertEqual(call.args, ("show startup-config",))

    @patch("tvi_automation.export_startup.connect")
    def test_preview(self, connect):
        with patch("sys.argv", ["export_startup.py", "--site", "HQ"]), redirect_stdout(io.StringIO()):
            self.assertEqual(mod.main(), 0)
        connect.assert_not_called()
