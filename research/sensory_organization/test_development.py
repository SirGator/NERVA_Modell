from copy import deepcopy
from unittest import TestCase

from .development import SEEDS, check_pause, designs, variant
from .organization import decide, fraction, future, scores, shifts
from .trials import build


class LocalOrganization(TestCase):
    def test_compare_windows_only_until_first_additional_change(self):
        x = {"lessons": [0] * 72, "exchanges": [18, 36]}
        y = {"lessons": [0] * 54 + [1] * 18, "exchanges": [18, 36, 54, 72]}
        check_pause(y, x)
        y["lessons"][53] = 1
        with self.assertRaises(ValueError):
            check_pause(y, x)

    def test_timing_and_alignment_require_actual_spikes(self):
        history = [{1: 591, 2: 591, 3: 1311}, {2: 600, 3: 1300}, {1: 500, 3: 1311}, {}]
        self.assertEqual(scores(1, 2, history), (1, 1, 0, 1))
        self.assertEqual(scores(1, 3, history), (0, 2, 2, 0))
        self.assertEqual(scores(3, 1, history), (0, 2, 0, 0))
        self.assertEqual(scores(1, 2, history, 1), (1, 1, 0, 1))
        self.assertEqual(scores(1, 2, history, 2), (1, 1, 0, 1))
        self.assertEqual(scores(1, 2, history, 3), (1, 1, 0, 1))
        self.assertEqual(scores(1, 2, [history[0], {}], 1), (1, 1, 0, 0))
        self.assertEqual(
            future([[1, 2], [0, 2], [0, 1]], [[[0, 590], [1, 600], [2, 1311]]], range(3), 2), 1 / 3
        )

    def test_coincident_choice_uses_same_sign_local_alternatives(self):
        rows = [[0] * 12 for _ in range(480)]
        cells = [240, 241, 242, 243]
        sources = [250, 251, 252, 253]
        for s, t in zip(sources, cells, strict=True):
            rows[t][0] = s
        q = {"slots": [12 * i for i in cells], "sources": sources, "choice": 1, "aligned": [0, 4]}
        history = [
            {240: 591, 251: 591, 241: 1311, 250: 1311},
            {242: 1311, 253: 1311, 243: 591, 252: 591},
        ]
        layout = {"parts": 4, "bridges": 6}
        original = deepcopy(rows)
        used = set()
        args = layout, "synchronous", [2, 3], history, shifts(0)
        self.assertEqual(decide(q, rows, used, *args), 2)
        self.assertEqual([rows[t][0] for t in cells], [251, 250, 253, 252])
        with self.assertRaises(ValueError):
            decide(q, original, used, *args)
        for override in [
            {"aligned": [0, 0]},
            {"choice": 2, "aligned": [0, 0]},
            {"slots": [12 * i + 6 for i in cells]},
            {"sources": [250, 251, 252, 254]},
        ]:
            with self.assertRaises(ValueError):
                decide(q | override, original, set(), *args)

    def test_equal_budgets_and_separate_staggered_probes(self):
        self.assertEqual(len(designs()), 54)
        self.assertEqual(len(SEEDS), 6)
        for rule in ("synchronous", "shuffled", "random"):
            a, b = [build(SEEDS[0], 0, variant("interleaved", rule, x)) for x in (False, True)]
            self.assertEqual(a["development"]["at"], b["development"]["at"][:2])
            self.assertEqual(len(a["probes"]), 49)
            self.assertEqual(
                [r["cue"] for r in a["probes"][25:37]], [r["cue"] for r in a["probes"][12:24]]
            )
            self.assertEqual({q["stagger"] for q in a["probes"][25:]}, {100, 300})
            self.assertEqual(a["lessons"], b["lessons"])
            self.assertFalse(any("stagger" in q for q in a["lessons"]))
        self.assertEqual(fraction([[t] * 6 for t in range(480)]), 1)
