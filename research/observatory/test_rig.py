import unittest
from unittest.mock import call, patch

from . import rig


class SnapshotTests(unittest.TestCase):
    def test_completed_save_resumes_guest(self):
        stream = object()
        with patch.object(rig, "request", side_effect=[{}, "", {}]) as request:
            rig.snapshot(stream, True, "saved")
        self.assertEqual(request.call_args_list, [
            call(stream, "stop"),
            call(stream, "human-monitor-command", **{"command-line": "savevm saved"}),
            call(stream, "cont"),
        ])

    def test_timed_out_monitor_command_keeps_original_error(self):
        with patch.object(rig, "request", side_effect=[{}, TimeoutError("save pending")]) as request:
            with self.assertRaisesRegex(TimeoutError, "save pending"):
                rig.snapshot(object(), True, "saved")
        self.assertEqual(request.call_count, 2)
