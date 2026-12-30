from collections import Counter
from itertools import product
from unittest import TestCase

from .forecast import action, build, exposures, prediction, topology, validate_frame
from .forecast_confirmation import SEEDS, designs
from .forecast_search import designs as pilot


class Forecast(TestCase):
    def test_action_and_prediction_are_strict_and_precede_feedback(self):
        lamps = [list(range(16)), list(range(16, 32))]
        for a, b, expected in [(3, 0, -2), (4, 3, -1), (4, 2, 0), (2, 4, 1), (16, 16, -1)]:
            early = (
                [[640, 991]]
                + [[916 + i, 2141] for i in range(a)]
                + [[932 + i, 2141] for i in range(b)]
            )
            frame = {"before": early, "after": [[932 + i, 3800] for i in range(16)]}
            self.assertEqual(prediction(frame, lamps), expected)
            self.assertEqual(action(frame, [0, 1]), 0)
            frame["before"].insert(1, [643, 1591])
            self.assertIsNone(action(frame, [0, 1]))

    def test_forecast_does_not_change_visual_policy_or_expose_lamp_assignment(self):
        for name, cfg in (pilot() | designs()).items():
            first, second = [build(30020, w, cfg) for w in (0, 1)]
            self.assertFalse(first["forecast"].pop("invert"))
            self.assertTrue(second["forecast"].pop("invert"))
            self.assertEqual(first, second, name)
            self.assertEqual(len(first["lessons"]), 36)
            f = first["forecast"]
            self.assertEqual(len(f["probes"]), 32)
            self.assertTrue(all(q["feedback"] is None for q in f["probes"][:29]))
            self.assertTrue(all(not q.get("reverse") for q in f["probes"][:29]))
            self.assertTrue(
                all(set(q) == {"cue", "context", "state", "feedback"} for q in f["probes"][:29])
            )
            self.assertEqual(sorted(i for bank in f["senses"] for i in bank), list(range(32)))

    def test_scrambled_control_halves_every_outcome_with_the_same_timing_and_inputs(self):
        for s in SEEDS:
            cfg = designs()
            baseline = exposures(s, cfg["bundle-0"])
            scrambled = exposures(s, cfg["scrambled-0"])
            quota = Counter()
            for a, b in zip(baseline, scrambled, strict=True):
                reverse = b.pop("reverse")
                self.assertEqual(a, b)
                quota[b["cue"], b["context"], reverse] += 1
            self.assertEqual(len(quota), 24)
            self.assertEqual(set(quota.values()), {2})
            self.assertEqual(set(Counter(q["feedback"] for q in baseline).values()), {12})

    def test_invalid_movements_cannot_receive_an_effect(self):
        cfg = topology()
        f = build(30010, 0, cfg)["forecast"]
        blank = f["probes"][28]
        for movement, effect in product((0, None), (0, None)):
            bad = {
                "before": [],
                "after": [],
                "action": movement,
                "lamp": effect,
                "changes": [[0, 0], [0, 0]],
            }
            if movement is None and effect is None:
                self.assertEqual(validate_frame(bad, blank, f, 400, False), ())
            else:
                with self.assertRaises(ValueError):
                    validate_frame(bad, blank, f, 400, False)
