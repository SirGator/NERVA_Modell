from random import Random
from unittest import TestCase

from .growth_confirmation import CONDITIONS, SEEDS, TIMES, designs, report
from .specificity import measure, scores


class ViewSpecificity(TestCase):
    def test_constant_timing_or_views_have_no_identity_advantage(self):
        times = [[[240, 591], [241, 1311], [242, 600]]] * 12
        self.assertEqual(abs(scores(times)).max(), 0.0)
        with self.assertRaises(ValueError):
            scores([[]] * 12)

    def test_exact_cross_view_controls_cancel_same_image(self):
        rng = Random(81)
        trials = [
            {i: rng.choice([591, 1191, 1311]) for i in range(240, 480) if rng.random() < 0.17}
            for _ in range(12)
        ]
        data = [list(r.items()) for r in trials]
        rows = [[240 + (i + j + 1) % 240 for j in range(6)] for i in range(480)]
        actual = measure(scores(data), rows)
        tally = norm = 0
        for i, response in enumerate(trials):
            for target, t in response.items():
                for j, other in enumerate(trials):
                    if i // 4 == j // 4:
                        continue
                    for source in rows[target]:
                        if i % 4 == j % 4:
                            norm += 1
                        if source in other and abs(other[source] - t) <= 200:
                            tally += 3 if i % 4 == j % 4 else -1
        self.assertAlmostEqual(actual, tally / (3 * norm))
        swapped = data[8:] + data[:8]
        self.assertAlmostEqual(actual, measure(scores(swapped), rows))

    def test_schedule_and_paired_contrasts(self):
        self.assertEqual(len(designs()), 28)
        simple = {
            str(s): {
                f"{t}-{k}": {"kept": 0.2, "specific": float(k == "synchronousmore")}
                for k in CONDITIONS
                for t in TIMES
            }
            for s in SEEDS
        }
        x = report(simple)
        self.assertEqual(x["primary"]["specific"]["mean"], 1.0)
        self.assertEqual(x["primary"]["kept"]["mean"], 0.0)
        self.assertEqual(x["primary"]["specific"]["coverage"], 0.975)
        self.assertEqual(x["primary"]["specific"]["n"], 32)
