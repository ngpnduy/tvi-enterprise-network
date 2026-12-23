import contextlib
import io
from unittest import TestCase
from unittest.mock import patch
from subprocess import CompletedProcess

from tvi_automation.backup_batch import run_batch


class BatchTests(TestCase):
    @patch("tvi_automation.backup_batch.subprocess.run")
    def test_continues_after_failure(self, run):
        run.side_effect = [CompletedProcess([], 1), CompletedProcess([], 0)]
        log = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()):
            result = run_batch(["TVI-HN-ACC01", "TVI-HQ-ACC02"], 240, log)
        self.assertEqual(result, 1)
        self.assertEqual([c.args[0][4] for c in run.call_args_list],
                         ["TVI-HN-ACC01", "TVI-HQ-ACC02"])
        self.assertEqual(log.getvalue().splitlines(),
                         ["TVI-HN-ACC01 FAILED exit=1", "TVI-HQ-ACC02 CAPTURE_COMPLETE exit=0"])
