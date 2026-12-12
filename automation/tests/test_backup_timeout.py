from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from netmiko.exceptions import ReadTimeout
from backup_device import capture


class BackupTimeoutTests(TestCase):
    @patch("backup_device.connect")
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
