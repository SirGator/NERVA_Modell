import unittest

from neural_scaling import runner

from . import study


class ReplayResults(unittest.TestCase):
    def test_accounting_preserves_the_paired_baselines(self):
        observations = runner.load(study.RESULTS / "observations.json.gz")
        prior = runner.load(study.baseline.RESULTS / "observations.json.gz")
        summary = study.summarize(observations)
        self.assertEqual(summary, runner.load(study.RESULTS / "summary.json"))
        for arm in ("control", "global"):
            self.assertEqual(
                [run for run in observations["runs"] if run["arm"] == arm],
                [run for run in prior["runs"] if run["arm"] == arm],
            )
        miss_runs = [run for run in observations["runs"] if run["arm"] == "miss"]
        self.assertEqual(len(miss_runs), 6)
        for run in miss_runs:
            global_run, = (candidate for candidate in prior["runs"] if
                           (candidate["source"], candidate["seed"], candidate["arm"])
                           == (run["source"], run["seed"], "global"))
            self.assertEqual(run["rows"], global_run["rows"])
        for group in summary["groups"]:
            self.assertEqual(group["fair_ab_expected"], group["late_slots"] / 2)
            self.assertLessEqual(group["late_native_visible"], group["visible"])
