"""Small checks of paired gates, original-only acquisition and matched exposure."""

import unittest
from itertools import product

from . import analysis, study


class Tests(unittest.TestCase):
    def test_schedule(self):
        measured, mapping, _ = study.fixtures()
        original = measured["original"][1]
        for seed in study.SEEDS:
            schedule = study.schedule(seed, original)
            for block in (schedule[:84], schedule[84:]):
                self.assertCountEqual(block, product(original, study.base.ACTIONS))
            for variant in ("palette", "shift"):
                self.assertTrue(set(mapping[variant].values()).isdisjoint(original))

    def test_action_and_wait_reconstructed(self):
        groups = [list(range(i, i + 8)) for i in range(0, 32, 8)]
        probe = {"op": "probe", "action": "wait", "quorum_us": [None] * 4, "opportunity": 169,
                 "spikes": [], "feature_count": 0, "features": [], "brakes": [0] * 4}
        self.assertEqual(analysis.verify_probe(probe, [], groups, "standard", 169), "wait")
        with self.assertRaises(ValueError):
            analysis.verify_probe(probe | {"action": 0}, [], groups, "standard", 169)

    def test_paired_transfer_requires_the_same_rule(self):
        rows = [{"seed": s, "view": v, "arm": a, "stage": t,
                 "effective": 11 + 2 * int(t == "after" and a in study.LEARNERS)}
                for s, v, a, t in product(study.SEEDS, study.APPEARANCES, study.ARMS, study.STAGES)]
        self.assertTrue(analysis.gates(rows)[0]["local_reserve"]["passed"])
        for r in rows:
            if r["stage"] != "after" or r["seed"] > 95032:
                continue
            if (r["view"], r["arm"]) in (("shift", "local_reserve"), ("palette", "standard")):
                r["effective"] = 11
        result, _ = analysis.gates(rows)
        self.assertFalse(any(g["passed"] for g in result.values()))
        self.assertEqual(result["local_reserve"]["views"]["shift"]["wins"], 4)
        self.assertTrue(result["local_reserve"]["views"]["original"]["passed"])

    def test_higher_postscore_is_insufficient_without_acquisition(self):
        rows = [{"seed": s, "view": v, "arm": a, "stage": t,
                 "effective": 11 + 3 * int(a in study.LEARNERS)}
                for s, v, a, t in product(study.SEEDS, study.APPEARANCES, study.ARMS, study.STAGES)]
        self.assertFalse(analysis.gates(rows)[0]["local_reserve"]["passed"])

    def test_action_frequency_null_and_escape_strata_include_wait(self):
        measured, _, _ = study.fixtures()
        _, images, transitions = measured["original"]
        # Always choosing escape gives 18 effects. Waiting instead in all
        # three ineffective cases preserves the score but changes its null.
        rows = []
        for image in images:
            works = int(transitions[image, "esc"][0] != image)
            rows.append({"arm": "test", "stage": "after", "seed": 0, "view": "original",
                         "image": image, "action": "esc" if works else "wait", "effective": works,
                         "wait": 1 - works, "possible": sum(transitions[image, key][0] != image
                                                          for key in study.base.ACTIONS),
                         "useful_braked": 0, "all_useful_braked": 0})
        baselines = analysis.action_baselines(rows)
        expected = baselines["marginals.csv"][0]
        self.assertEqual((expected["n"], expected["effective"], expected["numerator"],
                          expected["denominator"]), (21, 18, 18 * 18, 21))
        stratified = {r["escape_works"]: r for r in baselines["strata.csv"]}
        self.assertEqual(stratified[0]["wait"], 3)
        self.assertEqual(stratified[1]["effective"], 18)
