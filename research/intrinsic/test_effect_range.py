import unittest

import numpy as np

from . import effect_range as effect


class EffectRangeTest(unittest.TestCase):
    def test_exact_threshold_and_copy_free_entry(self):
        on = np.zeros((3, 300), dtype=bool)
        on[0, :198] = True
        on[1, :204] = True
        on[2, :220] = True
        self.assertEqual(effect.response(on, list(range(247)), 16), [])
        self.assertEqual(effect.response(on, list(range(247)), 4), [0, 1, 2])
        self.assertEqual(effect.response(on, list(range(247)), "dual"), [0, 1, 2])
        self.assertEqual(effect.response(on, list(range(8)), "dual"), [])
        self.assertEqual(effect.response(on, [], "dual"), [])
        exact = np.ones((1, 8), bool)
        self.assertEqual(effect.response(exact, range(8), 16), [0])
        self.assertEqual(effect.response(exact, range(7), 1), [])

    def test_strict_tie_suppresses_every_extra_port(self):
        on = np.ones((4, 24), dtype=bool)
        on[0, :2] = False
        on[2, :4] = False
        on[3, :1] = False
        self.assertEqual(effect.response(on, range(24)), [1, 3])
        self.assertEqual(effect.response(on, range(24), 4), [0, 1, 2, 3])
        self.assertEqual(effect.response(on, range(24), "dual"), [1, 3])
        self.assertEqual(effect.response(on[::-1], range(24), "dual"), [0, 2])

    def test_independent_set_rule_and_no_mutation(self):
        rng = np.random.default_rng(215)
        for size in (0, 7, 8, 24, 80, 247):
            active = list(range(size))
            on = np.zeros((29, 300), bool)
            on[:, :size] = True
            for i, row in enumerate(on):
                chosen = rng.choice(300, i*3, replace=False)
                row[chosen] = ~row[chosen]
            original = on.copy()
            expected = {}
            for factor in range(1, 17):
                expected[factor] = [i for i, row in enumerate(on)
                                    if size-factor*len(set(active) ^ set(np.flatnonzero(row))) >= 8]
                self.assertEqual(effect.response(on, active, factor), expected[factor])
            self.assertEqual(effect.response(on, active, "dual"), expected[16] or expected[4])
            np.testing.assert_array_equal(on, original)

    def test_invalid_factors_and_duplicate_pattern(self):
        on = np.ones((1, 16), bool)
        for factor in (0, 17, True, 4.0, "4"):
            with self.assertRaises(ValueError):
                effect.response(on, [1], factor)
        for active in ([1, 1], [-1], [16], [False], [0.5]):
            with self.assertRaises(ValueError):
                effect.response(on, active)

    def test_previous_action_only_and_control_partitions(self):
        on = np.ones((29, 8), bool)
        sequence = []
        for slot in range(17):
            sent = ["a"] if slot in (6, 8) else []
            row = dict(slot=slot, i=slot, trial=0, episode=0, sent=sent,
                       role="own" if 6 <= slot < 16 else "blocked",
                       external=["ret"] if slot == 0 else [],
                       executed=sequence[-1]["sent"] if slot else [],
                       perturb=["backspace"] if slot in (6, 9) else [],
                       net=dict(local=dict(active=list(range(8)) if slot in (1, 7) else [])))
            sequence.append(row)
        events = effect.windows(on, sequence)
        groups = effect.groups(events)
        self.assertEqual([e["i"] for e in groups["resets"]], [0, 6])
        self.assertEqual([e["i"] for e in groups["demo_enter"]], [1])
        self.assertEqual([e["i"] for e in groups["own_lab"]], [7])
        self.assertEqual([e["i"] for e in groups["own"]], [9])
        self.assertEqual([e["i"] for e in groups["lab"]], [10])
        self.assertEqual([e["i"] for e in groups["optical_empty"]], [9])
        self.assertEqual(len(groups["outside"]), 14)
        self.assertEqual(len(groups["no_action"]), 11)
        self.assertEqual(effect.summary(groups["outside"], "dual")["fired"], 0)
        self.assertEqual(effect.summary(groups["optical"], "dual")["ambiguous"], 1)
        sequence[7]["executed"] = ["backspace"]
        with self.assertRaises(ValueError):
            effect.windows(on, sequence)

    def test_exact_confusion_and_multiple_outputs_are_disjoint(self):
        rows = [dict(target="a", fired={"4":keys}) for keys in
                (["a"], ["a", "s"], ["s"], [], ["s", "d"])]
        result = effect.summary(rows, 4)
        self.assertEqual((result["exact"], result["ambiguous"], result["wrong_single"],
                          result["silent"], result["off_target"]), (1, 2, 1, 1, 3))


if __name__ == "__main__":
    unittest.main()
