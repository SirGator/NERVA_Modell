"""Tablet retry policy against simulated QMP replies. No socket is opened."""

import json
import unittest
from unittest.mock import MagicMock, patch

from . import rig

MISSING = {"class": "GenericError", "desc": "Input handler not found for event type abs"}


class TabletRetryTests(unittest.TestCase):
    def setUp(self):
        self.log = []
        self.stream = MagicMock()
        self.device = rig.Device(self.stream, self.log.append)
        self.device.pointer = [100, 200]

    @patch.object(rig.time, "sleep")
    def test_explicit_rejection_retries_both_axes_and_logs_once(self, sleep):
        # Exercise the actual QMP request parser, including an asynchronous event.
        self.stream.__iter__.return_value = iter(
            [
                json.dumps({"event": "RESUME"}),
                json.dumps({"error": MISSING}),
                json.dumps({"return": {}}),
            ]
        )
        self.assertFalse(self.device.direction(1, -1, "neuronal"))
        sleep.assert_called_once_with(0.05)
        messages = [json.loads(c.args[0]) for c in self.stream.write.call_args_list]
        expected = {
            "execute": "input-send-event",
            "arguments": {
                "events": [
                    {"type": "abs", "data": {"axis": "x", "value": 1124}},
                    {"type": "abs", "data": {"axis": "y", "value": 0}},
                ]
            },
        }
        self.assertEqual(messages, [expected, expected])
        self.assertEqual(self.device.pointer, [1124, 0])
        self.assertEqual(len(self.log), 1)
        self.assertEqual(self.log[0]["values"], [1124, 0])
        self.assertEqual(self.log[0]["type"], "abs")

    @patch.object(rig.time, "monotonic", return_value=0)
    @patch.object(rig.time, "sleep")
    def test_persistent_rejection_is_bounded_even_with_a_stopped_clock(self, sleep, clock):
        failure = RuntimeError(MISSING)
        with (
            patch.object(rig, "request", side_effect=failure) as request,
            self.assertRaises(RuntimeError) as caught,
        ):
            self.device.direction(1, 0, "neuronal")
        self.assertIs(caught.exception, failure)
        self.assertEqual(request.call_count, 21)
        self.assertEqual(sleep.call_count, 20)
        self.assertEqual(self.device.pointer, [100, 200])
        self.assertFalse(self.log)

    @patch.object(rig.time, "monotonic", side_effect=[0, 0.99, 1.03])
    @patch.object(rig.time, "sleep")
    def test_slow_reply_leaves_only_the_remaining_time(self, sleep, clock):
        with (
            patch.object(rig, "request", side_effect=RuntimeError(MISSING)) as request,
            self.assertRaises(RuntimeError),
        ):
            self.device.direction(1, 0, "neuronal")
        self.assertEqual(request.call_count, 1)
        self.assertAlmostEqual(sleep.call_args.args[0], 0.01)
        self.assertFalse(self.log)

    @patch.object(rig.time, "sleep")
    def test_other_errors_never_retry(self, sleep):
        for failure in (
            TimeoutError("unknown delivery"),
            RuntimeError("QMP disconnected"),
            RuntimeError({"desc": MISSING["desc"] + " (other)"}),
            RuntimeError({"desc": "Input handler not found for event type rel"}),
        ):
            with (
                self.subTest(failure=failure),
                patch.object(rig, "request", side_effect=failure) as request,
            ):
                with self.assertRaises(type(failure)) as caught:
                    self.device.move(0, 1, "neuronal", absolute=True)
                self.assertIs(caught.exception, failure)
                self.assertEqual(request.call_count, 1)
        sleep.assert_not_called()
        self.assertFalse(self.log)

    @patch.object(rig.time, "sleep")
    def test_other_inputs_never_retry_even_on_the_same_error(self, sleep):
        for action in (
            lambda: self.device.move(2, 1, "neuronal"),
            lambda: self.device.set_keys(["a"], "neuronal"),
            lambda: self.device.button("left", True, "neuronal"),
        ):
            with patch.object(rig, "request", side_effect=RuntimeError(MISSING)) as request:
                with self.assertRaises(RuntimeError):
                    action()
                self.assertEqual(request.call_count, 1)
        sleep.assert_not_called()
        self.assertFalse(self.device.held or self.device.buttons or self.log)
