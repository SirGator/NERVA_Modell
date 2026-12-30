"""Test attribution after both blocks separately from raw changes in the trained network."""

from copy import deepcopy
from unittest import TestCase

from . import audit_visual_carry as audit
from . import visual_carry as study


class CrossedRules(TestCase):
    def test_schedule_and_all_treatments_are_independently_reconstructed(self):
        self.assertEqual(study.SEEDS, list(audit.SEEDS))
        self.assertEqual(study.REVISION, audit.REVISION)
        specs = study.designs()
        self.assertEqual(len(specs), 8)
        for profile, graph in audit.GROUPS:
            for mode, rule in audit.MODES:
                spec = specs[f"{profile}_{graph}_{mode}"]
                task = audit.assignment(study.SEEDS[0], profile, graph, rule)
                self.assertEqual(study.study.request(study.SEEDS[0], spec), task)
                self.assertTrue(task["neuromodulation"])
                self.assertEqual(task["lessons"][24:26], [48] * 2)
                self.assertEqual(task["lessons"][50:], [48] * 2)

    def test_paired_decision_requires_direction_consistency_and_protection(self):
        def table(gain, wins, changed, second):
            a = {"first_core": {"exact": 0, "changed": 7}, "second_core": {"exact": 5}}
            pairs = {}
            for seed in range(24):
                b = deepcopy(a)
                if seed < wins:
                    b["first_core"]["exact"] = 1 + (gain - wins if seed == 0 else 0)
                b["first_core"]["changed"] -= int(seed < changed)
                b["second_core"]["exact"] -= int(seed < second)
                pair = {
                    "direct": a,
                    "carry": b,
                    "difference": {"core": int(seed < 12), "motor": int(seed < 11), "keys": 0},
                }
                pairs[str(seed)] = {k: pair for k in study.GROUPS}
            return pairs

        for gain, wins, change, second, expected in (
            (15, 12, 8, 8, True),
            (14, 12, 8, 8, False),
            (15, 11, 8, 8, False),
            (15, 12, 9, 8, False),
            (15, 12, 8, 9, False),
        ):
            starts = table(gain, wins, change, second)
            values = study.decisions(starts)
            self.assertEqual(values, audit.judgments(starts))
            for v in values.values():
                self.assertEqual(v["preservation"], expected)
                self.assertTrue(v["core"]["frequent"])
                self.assertFalse(v["motor"]["frequent"])
                self.assertFalse(v["keys"]["frequent"])

    def test_matched_histories_and_exact_times(self):
        blank = {"start": 1, "end": 50000, "input": 0, "core": [], "motor": [], "keys": []}
        image = blank | {"input": 5, "core": [[781, 10]], "motor": [[1, 10]], "keys": [1]}
        treatment = {
            "history": [[[4, 2, 1, 1]], [[2, 2, 1, 0]]],
            "weights": [10, 20],
            "trials": [deepcopy(image) for _ in range(12)] + [blank],
        }

        def block():
            return {k: deepcopy(treatment) for k in ("none", "first", "second", "both")}

        x = {
            "initial": [9, 20],
            "seed": 11,
            "architecture": "Cortical",
            "sensor": {},
            "config": {},
            "graph": {},
            "interference": {"parts": [], "layout": None, "ab": block(), "ba": block()},
        }
        y = deepcopy(x)
        both = y["interference"]["ba"]["both"]
        both["weights"][0] += 1
        both["trials"][5]["core"][0][1] += 1
        both["trials"][7]["motor"] = []
        both["trials"][7]["keys"] = []
        diff = study.compare(x, y)
        self.assertEqual(diff, audit.differences(x, y))
        self.assertEqual(diff["weights"], 1)
        self.assertEqual(diff["core"], 1)
        self.assertEqual(diff["core_counts"], 0)
        self.assertEqual(diff["motor_counts"], 1)
        self.assertEqual(diff["keys"], 1)
        frozen = audit.learning_control(x)
        changed = audit.learning_control(y)
        self.assertEqual((frozen["probes"], frozen["active_choices"]), (24, 24))
        self.assertEqual(changed["active_choices"], 23)
        for level in study.READOUTS:
            self.assertEqual(frozen[level + "_vs_frozen"], 0)
            self.assertEqual(changed[level + "_vs_frozen"], 1)
        for change in ("control", "initial", "blank", "input", "lessons"):
            z = deepcopy(y)
            ab = z["interference"]["ab"]
            if change == "control":
                ab["none"]["weights"][0] += 1
            elif change == "initial":
                z["initial"][0] += 1
            elif change == "blank":
                ab["both"]["trials"][-1]["core"] = [[781, 10]]
            elif change == "input":
                ab["both"]["trials"][0]["input"] += 1
            else:
                ab["second"]["history"][0][0][0] += 1
            with self.subTest(case=change), self.assertRaises(ValueError):
                study.compare(x, z)
