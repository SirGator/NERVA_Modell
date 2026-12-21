"""Check the replay accounting and its fixed-context invariance controls."""

import unittest

from neural_scaling import runner

from . import study


class ReplayResults(unittest.TestCase):
    def test_summary_excludes_forced_trials(self):
        observations = runner.load(study.RESULTS / "observations.json.gz")
        summary = study.summarize(observations)
        self.assertEqual(summary, runner.load(study.RESULTS / "summary.json"))
        for phase in summary:
            self.assertLessEqual(phase["late_native_visible"], phase["native_visible"])
            self.assertLessEqual(phase["visible"] - phase["native_visible"], len(phase["interventions"]))

    def test_single_context_matches_global_controller(self):
        observations = runner.load(study.RESULTS / "observations.json.gz")
        runs = {(run["seed"], run["arm"]): run for run in observations["runs"]
                if run["source"] != "varied"}
        self.assertEqual(len(runs), 12)
        for seed in {seed for seed, _ in runs}:
            self.assertEqual(runs[seed, "global"]["rows"], runs[seed, "indexed"]["rows"])
