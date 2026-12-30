from unittest import TestCase

from . import calibrate, confirm, priming, recruitment, survey
from .estimates import compare, decision, diff, estimate


class StartFamilies(TestCase):
    def test_confirm_repeats_only_declared_conditions(self):
        old = set(survey.SEEDS + recruitment.SEEDS + priming.SEEDS + calibrate.SEEDS)
        self.assertFalse(old & set(confirm.SEEDS))
        self.assertEqual(len(confirm.SEEDS), 48)
        self.assertEqual(len(confirm.cases()), 32)
        for k, v in confirm.cases().items():
            self.assertEqual(v, survey.cases()[k])

    def test_pairing_and_coverage(self):
        x = {2: {"a": 0.25}, 1: {"a": 0.125}}
        y = {1: {"a": 0.625}, 2: {"a": 0.25}}
        self.assertEqual(diff(x, y, "a"), [-0.5, 0.0])
        with self.assertRaises(ValueError):
            diff(x, {}, "a")
        with self.assertRaises(ValueError):
            estimate([0.2])
        with self.assertRaises(ValueError):
            estimate([float("nan"), 1])
        self.assertEqual(estimate([0, 1])["interval"], [0, 1])
        keys = (
            "kept",
            "acquire",
            "lost",
            "gained",
            "known",
            "old",
            "new",
            "both",
            "accuracy",
            "full",
            "silent",
            "tie",
            "spikes",
            "late",
        )
        sample = {s: dict.fromkeys(keys, 1) for s in range(3)}
        control = {s: dict.fromkeys(keys, 0) for s in range(3)}
        result = compare(sample, control, True)
        self.assertEqual(result["kept"]["coverage"], 0.975)
        self.assertEqual(result["both"]["coverage"], 0.95)
        self.assertEqual(decision(result), "useful")
        result["new"] = estimate([-0.10] * 3)
        self.assertEqual(decision(result), "unresolved")
        self.assertEqual(decision(compare(sample, sample, True)), "within_bounds")
        self.assertEqual(decision(compare(control, sample, True)), "harm")
