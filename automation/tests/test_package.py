from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile
import subprocess
import sys

from package_step9 import build, SOURCE


class SubmissionTest(TestCase):
    def test_clean_extract_and_offline_execution(self):
        import shutil
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "part.zip"
            build(target)
            with self.assertRaises(FileExistsError):
                build(target)
            with ZipFile(target) as archive:
                self.assertFalse(any(name.endswith((".cfg", ".log")) or "known_hosts" in name
                                     for name in archive.namelist()))
                archive.extractall(root)
            for label in ("HQ", "Hanoi", "DaNang"):
                folder = root / "Configurations" / (label + "_Startup_Configs")
                folder.mkdir(parents=True)
                for path in (SOURCE.parent / "configurations" / label.lower()).glob("*_startup.cfg"):
                    shutil.copy(path, folder)
            result = subprocess.run([sys.executable, "Automation/auto_provision.py", "--offline", "--all"],
                                    cwd=root, capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.count(" OFFLINE_PLAN stage=export"), 12)
            self.assertTrue((root / "Automation/logs/automation.log").stat().st_size)
