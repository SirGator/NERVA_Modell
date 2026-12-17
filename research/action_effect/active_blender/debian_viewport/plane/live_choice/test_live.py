"""Reject swapped motor labels, missing receipts and mismatched physiological inputs."""

from copy import deepcopy
from unittest import TestCase

from neural_scaling import runner

from . import capture as c, replay


class PlaneChoice(TestCase):
    @classmethod
    def setUpClass(cls):
        bundle = runner.load(c.ARCHIVE)
        cls.samples = bundle["samples"]
        cls.active = bundle["sessions"][0]

    def test_paired_receptors(self):
        self.assertEqual(len(replay.validate_exposure(self.samples)), 8)
        self.assertEqual([r["motor"] for r in self.samples], [0, 1, 1, 0, 3, 2, 2, 3])
        damaged = deepcopy(self.samples)
        damaged[0]["pulses"] = []
        with self.assertRaises(ValueError):
            replay.validate_exposure(damaged)

    def test_wrong_modal_and_hardware(self):
        for name, value in (("after_pose", [1, 0]), ("reports", [["down"]]), ("event", None)):
            session = deepcopy(self.active)
            session["rows"][0][name] = value
            with self.assertRaises(ValueError):
                replay.check(session, self.samples)

    def test_motor_copy_and_quorum(self):
        for name, value in (("trace_copy", []), ("quorum_us", [1, 2, 3, 4])):
            session = deepcopy(self.active)
            session["rows"][0]["proposal"][name] = value
            with self.assertRaises(ValueError):
                replay.check(session, self.samples)

    def test_feedback_contract(self):
        self.assertEqual(c.feedback("up", [[250, 1]]), {"op": "feedback", "motor": 3, "pulses": [[250, 1]]})
        self.assertEqual(c.feedback("wait", []), {"op": "feedback", "motor": "wait", "pulses": []})

    def test_initial_divergence(self):
        active, cut = runner.load(c.ARCHIVE)["sessions"][:2]
        self.assertEqual(active["practice"], cut["practice"])
        for i in range(3):
            for name in ("tonic", "key", "pulse", "receipt"):
                self.assertEqual(active["rows"][i][name], cut["rows"][i][name])
        a, b = active["rows"][3], cut["rows"][3]
        self.assertEqual(a["before"], b["before"])
        self.assertEqual(a["proposal"]["outcome"], b["proposal"]["outcome"])
        self.assertEqual(a["proposal"]["outcome"]["brake"], [[421, 2]])
        self.assertEqual(a["proposal"]["quorum_us"], [19161, 19241, None, 19081])
        self.assertEqual(b["proposal"]["quorum_us"], [19161, 19241, 19001, 19081])

    def test_horizontal_candidates(self):
        from collections import Counter

        votes = Counter()
        for row in self.active["rows"]:
            proposal = row["proposal"]
            self.assertEqual(proposal["prepared_us"], [15161, 15241, 15001, 15081])
            self.assertEqual(proposal["ready_us"], [15831, 15911, 15671, 15751])
            times = proposal["quorum_us"]
            self.assertEqual(times[:2], [19161, 19241])
            winner = times[proposal["action"]]
            self.assertLess(winner, min(times[:2]))
            votes[row["key"], winner] += 1
        self.assertEqual(votes, {("down", 19001): 22, ("up", 19081): 10})
