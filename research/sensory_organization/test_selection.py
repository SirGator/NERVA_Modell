from collections import Counter
from unittest import TestCase

from .selection import BITS, TRAIN, build, parts, selective, targets
from .selection_search import designs, variant


class SelectiveAction(TestCase):
    def test_inconsistent_practice_matches_every_image_and_teaching_quota(self):
        for w in BITS:
            normal = build(29740, w, variant("SS"))["lessons"]
            reverse = build(29740, w, variant("NN"))["lessons"]
            self.assertEqual(reverse, build(29740, 1 - w, variant("SS"))["lessons"])
            for name in ("SN", "NS"):
                altered = build(29740, w, variant(name))["lessons"]
                self.assertEqual(
                    Counter(x["effect"] for x in normal), Counter(x["effect"] for x in altered)
                )
                self.assertEqual(sum(a != b for a, b in zip(normal, altered, strict=True)), 48)
                for a, b in zip(normal, altered, strict=True):
                    self.assertEqual(a | {"effect": None}, b | {"effect": None})

    def test_equal_input_for_opposite_policies(self):
        for name, spec in designs().items():
            first, second = [build(29720, w, spec) for w in BITS]
            self.assertEqual(len(first["lessons"]), 96, name)
            self.assertEqual(len(first["probes"]), 241, name)
            self.assertEqual(first["probes"], second["probes"])
            for p in first["probes"]:
                self.assertTrue(set(p) <= {"cue", "frames"})
            for a, b in zip(first["lessons"], second["lessons"], strict=True):
                x, y = a.pop("effect"), b.pop("effect")
                self.assertEqual(a, b)
                if x is None or y is None:
                    self.assertNotEqual(x, y)
                if len(a["frames"]) == 1 and "P" not in spec["program"]:
                    self.assertNotEqual(x is None, y is None)

    def test_balance_and_noninformative_control(self):
        for code in ("S", "F", "Y", "R", "P"):
            study = [build(29721, w, variant(code)) for w in BITS]
            for job in study:
                counts = Counter(p["effect"] for p in job["lessons"])
                self.assertEqual(counts[None], 24 if code in "SY" else 0)
                self.assertEqual(len({counts[i] for i in range(4)}), 1)
                if code == "S":
                    self.assertTrue(all(len(p["frames"]) == 1 for p in job["lessons"]))
            self.assertEqual(study[0]["lessons"] == study[1]["lessons"], code in "PR")
        with self.assertRaises(ValueError):
            build(29721, 0, variant("F!"))

    def test_ties_and_constant_silence_never_pass_a_reversal(self):
        def answer(pool):
            motor = [0] * 32
            if pool is not None:
                motor[8 * pool] = 10
            return {"motor": motor}

        data = [{k: answer(None) for k in parts(TRAIN)} for _ in BITS]
        self.assertEqual(
            selective(data, 42, TRAIN), {"hit": 0, "quiet": 1, "both": 0, "complete": 0}
        )
        for w in BITS:
            for v, i, s, q in parts(TRAIN):
                if q == s ^ w:
                    data[w][v, i, s, q] = answer(targets(42, 0)[i])
        self.assertEqual(set(selective(data, 42, TRAIN).values()), {1})
        for w in BITS:
            for v, i, s, q in parts(TRAIN):
                if q != s ^ w:
                    data[w][v, i, s, q] = {"motor": [1] * 32}
        self.assertEqual(
            selective(data, 42, TRAIN), {"hit": 1, "quiet": 0, "both": 0, "complete": 0}
        )
