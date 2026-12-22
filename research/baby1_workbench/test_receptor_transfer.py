import unittest
from unittest.mock import Mock, call, patch

from . import receptor_transfer


class ReceptorTransferTests(unittest.TestCase):
    def test_replay_verifies_each_distinct_frame_when_it_enters_the_trajectory(self):
        baseline = dict(input="first", after="first", decision="b", feedback=None)
        changed = dict(input="first", after="second", decision="left", feedback="left")
        model = Mock()
        model.step.side_effect = ("b", "b", "left", "b")
        rows = [baseline, baseline, changed, dict(baseline, input="second", after="second")]
        with (patch.object(receptor_transfer, "read_rgb", side_effect=[b"old", b"new"]) as read,
              patch.object(receptor_transfer, "queue_motor_feedback") as feedback):
            receptor_transfer.replay_rows(model, "frames", rows)
        self.assertEqual(read.call_args_list, [call("frames", "first"), call("frames", "second")])
        self.assertEqual(model.step.call_args_list, [call(b"old"), call(b"old"), call(b"old"), call(b"new")])
        feedback.assert_called_once_with(model, "left")

    def test_replay_rejects_an_unrelated_successor(self):
        row = dict(input="first", after="second", decision="b", feedback=None)
        model = Mock()
        model.step.return_value = "b"
        with (patch.object(receptor_transfer, "read_rgb", return_value=b"frame"),
              self.assertRaisesRegex(ValueError, "not consecutive")):
            receptor_transfer.replay_rows(model, "frames", [row, row])
