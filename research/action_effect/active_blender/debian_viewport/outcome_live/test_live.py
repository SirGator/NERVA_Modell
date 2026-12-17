"""Negative controls for the recorded free decisions and local credit assignment."""

from copy import deepcopy
from unittest import TestCase

from neural_scaling import runner

from . import capture, metrics, replay


class LiveTest(TestCase):
    @classmethod
    def setUpClass(cls):
        bundle = runner.load(capture.ARCHIVE)
        cls.sessions = bundle["sessions"]
        cls.pixels = runner.load(capture.RESULTS / "pixels.json.gz")

    def test_equal_warmup(self):
        for seed in capture.FAMILIES:
            train = list(capture.exposures(seed))
            self.assertEqual(len(train), 16)
            self.assertEqual([x["motor"] for x in train], ([0, 1] if seed % 2 else [1, 0]) * 8)
            self.assertTrue(all(set(x) == {"op", "motor", "tonic", "pulses"} for x in train))
            for arm in ("intact", "cut"):
                self.assertTrue(capture.initial(seed, arm)["learning"])
            self.assertFalse(capture.initial(seed, "frozen")["learning"])

    def test_unpaired_key_or_changed_action(self):
        for field, value in (("reports", [["left"]]), ("event", None), ("key", "right"), ("step", 8)):
            with self.subTest(field=field):
                lap = deepcopy(self.sessions[0])
                lap["rows"][0][field] = value
                with self.assertRaises(ValueError):
                    replay.check(lap)

    def test_omitted_practice_and_spurious_copy(self):
        lap = deepcopy(self.sessions[0])
        lap["practice"].pop()
        with self.assertRaises(ValueError):
            replay.check(lap)
        lap = deepcopy(self.sessions[0])
        lap["rows"][1]["proposal"]["trace_copy"] = []
        with self.assertRaises(ValueError):
            replay.check(lap)

    def test_detached_trace_or_false_freeze(self):
        lap = deepcopy(self.sessions[0])
        lap["rows"][0]["proposal"]["outcome"]["weights"][0] += 0.1
        with self.assertRaises(ValueError):
            replay.check(lap)
        lap = deepcopy(self.sessions[2])
        lap["rows"][-1]["receipt"]["outcome_weights"][0] += 0.1
        with self.assertRaises(ValueError):
            replay.check(lap)

    def test_missing_last_frame(self):
        with self.assertRaises(ValueError):
            metrics.steps(self.sessions[0], self.pixels[0][:-1])

    def test_repeated_hits_and_half_boundaries(self):
        rows = metrics.steps(self.sessions[2], self.pixels[2])
        self.assertEqual(sum(r["repeat_blocked"] for r in rows), 29)
        self.assertTrue(rows[16]["repeat_blocked"])
        self.assertEqual(sum(r["new_edge"] for r in rows[16:]), 0)

    def test_feedback_has_no_external_target(self):
        pulse = [[430, 42]]
        feedback = capture.live.sensory_request(17, "right", [[530, 87]], pulse)
        self.assertEqual(feedback, {"op": "feedback", "motor": 1, "pulses": pulse})
