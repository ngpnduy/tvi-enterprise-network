from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from netmiko.exceptions import ReadTimeout
from tvi_automation.backup_device import capture


class BackupTimeoutTests(TestCase):
    @patch("tvi_automation.backup_device.connect")
    def test_slow_link_and_timeout(self, connect):
        conn = connect.return_value.__enter__.return_value
        conn.find_prompt.return_value = "TVI-DN-DIST02#"
        device = {"hostname": "TVI-DN-DIST02"}
        logger = Mock()
        with TemporaryDirectory() as folder:
            path = Path(folder)
            conn.send_command.side_effect = ReadTimeout("test")
            with self.assertRaises(ReadTimeout):
                capture(device, "user", "test", path, logger)
            conn.send_command.assert_called_once_with("show running-config", read_timeout=90)
            self.assertEqual(list(path.iterdir()), [])
            conn.send_command.reset_mock()
            conn.send_command.side_effect = ["hostname TVI-DN-DIST02\nend", "IOS", "Vlan99"]
            capture(device, "user", "test", path, logger, read_timeout=240)
            self.assertEqual(len(list(path.iterdir())), 3)
            self.assertEqual([c.kwargs["read_timeout"] for c in conn.send_command.call_args_list],
                             [240, 240, 240])

    def test_single_backup_name_and_safe_log(self):
        import contextlib
        import io
        import json
        import os
        from tvi_automation import backup_device as app
        from netmiko.exceptions import NetmikoAuthenticationException
        self.addCleanup(os.umask, os.umask(0o077))
        with TemporaryDirectory() as folder, contextlib.ExitStack() as stack:
            base = Path(folder)
            stack.enter_context(patch.object(app, "BASE", base))
            stack.enter_context(patch.object(app, "load_device", return_value={"hostname": "R1"}))
            stack.enter_context(patch.dict(os.environ, NET_USERNAME="tester", NET_PASSWORD="mock-value"))
            stack.enter_context(patch("sys.argv", ["backup_device.py"]))
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
            conn = stack.enter_context(patch.object(app, "connect"))
            session = conn.return_value.__enter__.return_value
            session.find_prompt.return_value = "R1#"
            session.send_command.side_effect = ["hostname R1\nend", "IOS", "Vlan99"]
            self.assertEqual(app.main(), 0)
            conn.side_effect = NetmikoAuthenticationException("mock-value")
            self.assertEqual(app.main(), 1)
            log = (base / "logs/automation.log").read_text()
            self.assertNotIn("mock-value", log)
            rows = [json.loads(line) for line in log.splitlines()]
            self.assertEqual(rows[-1]["error"], "NetmikoAuthenticationException")
            stamp = rows[1]["run_id"]
            self.assertTrue((base / "backups" / stamp / f"R1_{stamp}_backup.cfg").is_file())
