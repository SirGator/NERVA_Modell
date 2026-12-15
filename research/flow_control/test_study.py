"""Protocol tests independent of empirical success rates."""

import unittest
from collections import Counter
from random import Random

from .depth import FINAL, judge
from .jitter import design as confirmation
from .jitter import timing
from .matching import draw, valid_mean
from .study import design, task
from .transfer import STEPS, schedule
from .transfer import design as stress_design


class ProtocolTest(unittest.TestCase):
    def test_schedule(self):
        picks = {"out": [3.0, 0], "in": [1.5, 0], "both": [3.0, 0]}
        for group, n in (("archive", 12), ("calibration", 162), ("one", 336), ("two", 336)):
            jobs = list(design(group, picks))
            self.assertEqual(len(jobs), n)
            self.assertEqual(len({j["id"] for j in jobs}), n)
        jobs = [
            s
            for s in design("one", picks)
            if s["seed"] == 84001 and s["family"] == 8401 and s["overlap"] == 4
        ]
        trials = {s["model"]: task(s) for s in jobs if s["arm"] == "learn" and s["every"] == 6}
        for model in ("out", "in", "both", "depress"):
            self.assertEqual(trials["base"]["job"], trials[model]["job"])
        self.assertEqual([x["side"] for x in trials["both"]["limits"]], ["Outgoing", "Incoming"])

    def test_matching(self):
        cells = set(range(4))
        pools = [{0, 1}, {2, 3}]
        sample = draw(Random(123), {0, 1, 2}, cells, pools, [1] * 4, [1.0] * 4, True)
        self.assertEqual(len(sample), 3)
        self.assertEqual(sample & pools[0], {0, 1})
        self.assertIsNone(draw(Random(123), {0}, {1, 2, 3}, pools, [10, 1, 1, 1], [1.0] * 4, True))
        rows = [{"cue": i, "valid": 1, "correct2": int(i == 0)} for i in range(4)]
        self.assertEqual(valid_mean([*rows, rows[1], {"cue": 0, "valid": 0}]), 0.25)

    def test_transfer(self):
        arms = {}
        for s in stress_design():
            if s["seed"] == 84201 and s["family"] == 8421:
                data, groups, paths, tags = schedule(s)
                frames = data["job"]["frames"]
                self.assertEqual(len({j for pair in groups for g in pair for j in g}), 252)
                self.assertEqual(len(paths[0]), STEPS + 1)
                self.assertEqual(sum(t is None for t in tags), 318)
                self.assertTrue(all(len(f["cut"]) == 12 for f in frames if f["cut"]))
                arms[s["arm"]] = frames

        def dose(key):
            return Counter(x for f in arms[key] if not f["probe"] for x in f["pulses"])

        self.assertEqual(dose("scramble"), dose("out"))
        self.assertEqual(arms["both_base"], arms["both"])
        self.assertEqual(arms["out"], arms["frozen"])
        self.assertEqual(dose("out"), dose("test"))
        self.assertNotEqual(dose("out"), dose("train"))

    def test_strict_requires_absence_and_retention(self):
        answers = {
            (k, b, 0, v): [k > b] * (STEPS - b)
            for k in range(FINAL + 1)
            for b in range(STEPS)
            for v in ("clean", "omit", "cut", "sham")
        }
        self.assertTrue(judge(answers, 0, 8)["strict"])
        answers[3, 3, 0, "clean"][0] = True
        self.assertFalse(judge(answers, 0, 8)["strict"])
        answers[3, 3, 0, "clean"][0] = False
        answers[7, 0, 0, "omit"][1] = False
        self.assertFalse(judge(answers, 0, 2)["strict"])
        self.assertTrue(judge(answers, 0, 1)["strict"])

    def test_jitter_only_changes_training(self):
        jobs = list(confirmation())
        self.assertEqual(len({j["id"] for j in jobs}), 288)
        arms = {j["arm"]: timing(j)[0]["job"]["frames"] for j in jobs[:6]}
        for frames in arms.values():
            self.assertEqual(
                [x for x in frames if x["probe"]], [x for x in arms["train"] if x["probe"]]
            )

        def dose(key):
            return Counter((t < 2000, j) for f in arms[key] if not f["probe"] for t, j in f["pulses"])

        for arm in arms:
            self.assertEqual(dose("train"), dose(arm))
        for f in arms["grouped"]:
            if not f["probe"] and f["pulses"]:
                self.assertEqual(len({t for t, _ in f["pulses"]}), 2)
        for f, g in zip(arms["train"], arms["shuffled"], strict=True):
            self.assertEqual([t for t, _ in f["pulses"]], [t for t, _ in g["pulses"]])
