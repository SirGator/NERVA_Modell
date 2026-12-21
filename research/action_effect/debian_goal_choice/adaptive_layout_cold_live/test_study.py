import unittest

from neural_scaling import runner

from . import verify


class ColdStartTests(unittest.TestCase):
    def test_selected_seeds_match_the_screen(self):
        screen = verify.audit_screen(verify.RESULTS / "screen.jsonl")
        self.assertEqual(screen["cases"], 128)
        self.assertEqual(screen["longest_pre_effect_miss_streak"], 4)
        self.assertEqual(screen["eligible"], 10)

    def test_three_misses_trigger_one_trial_without_prior_success(self):
        policy = verify.study.controllers()["miss3"]
        for _ in range(3):
            self.assertEqual(policy.choose("a"), "a")
            policy.observe("a", False)
        self.assertEqual(policy.choose("a"), "b")
        policy.observe("b", False)
        self.assertEqual(policy.choose("a"), "a")

    def test_physical_summary_matches_the_recorded_experiment(self):
        bundle = runner.load(verify.RESULTS / "observations.json.gz")
        self.assertEqual(verify.audit(bundle), runner.load(verify.RESULTS / "summary.json"))
