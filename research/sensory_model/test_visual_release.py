"""Causal release comparison, including the case where differences change identities."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest import TestCase, skipUnless

from sensory_organization.trials import digest, read

from . import audit_visual_release as audit
from . import visual_release as study
from .__main__ import execute, setup
from .cohort import records
from .model import executable

BINARY = executable().with_name("visual_placement")
DATA = Path(__file__).parent / "results"


class Release(TestCase):
    def test_equal_totals_can_hide_a_change_of_cases(self):
        def row(n):
            return {"core": [[768, n]], "motor": [], "keys": []}

        out = study.transitions(
            [row(1), row(0), row(4)], [row(0), row(2), row(5)], [row(0)] * 3, [row(0)] * 3
        )
        self.assertEqual(
            [out["core_" + key] for key in ("removed", "remaining", "added")], [1, 1, 1]
        )
        self.assertEqual(out["motor_added"], 0)

    def test_both_criteria_are_required(self):
        def result(n, after):
            rows = {
                i: {
                    "hippocampal": {
                        "prior_reset_100": {"core": 219 - (n - 1) if i == 0 else int(i < n)},
                        "fresh_reset_100": {"core": after if i == 0 else 0},
                    }
                }
                for i in range(24)
            }
            return study.decision(rows)["passed"]

        self.assertFalse(result(15, 109))
        self.assertFalse(result(16, 110))
        self.assertTrue(result(16, 109))

    def test_archive_reconstructs_both_controls_and_rejects_bad_interventions(self):
        parent = records(study.ARCHIVE)
        release = records(DATA / "visual-release.jsonl.xz")
        for name, spec in study.designs().items():
            old, extra = next(parent), next(release)
            observed = extra["records"]
            study.check(31620, spec, observed)
            z = old["records"]["response"]
            self.assertEqual(digest(z), observed["parent"])
            expected = study.outcomes(z, observed["panels"])
            self.assertEqual(audit.replay(extra, old, 31620, name, Counter()), expected)
            for field in ("weights", "keys", "rest", "parent", "state"):
                trial = deepcopy(extra)
                plan = trial["records"]["panels"]["reset"]
                if field == "weights":
                    plan["weights"][0] ^= 1
                elif field == "keys":
                    plan["20"][0]["keys"] = [999]
                elif field == "rest":
                    plan["rest"][0][0] = 1
                elif field == "parent":
                    trial["records"]["parent"] = "0" * 64
                elif name == "hippocampal":
                    plan["report"]["contacts"][0][2][1][0] ^= 1
                else:
                    plan["report"]["changed"] = 1
                with self.subTest(field=field, name=name), self.assertRaises(ValueError):
                    audit.replay(trial, old, 31620, name, Counter())

    @skipUnless(BINARY.is_file(), "build visual_placement first")
    def test_command_reports_bilateral_change_separately(self):
        original = read(DATA / "visual-placement-estimates.json.gz")
        extra = read(DATA / "visual-release-estimates.json.gz")
        args = setup().parse_args(["placement", "--architecture", "hippocampal", "--reset-release"])
        v = execute(args)["profiles"]["hippocampal"]
        self.assertEqual(v["counts"], original["starts"]["31620"]["hippocampal"])
        self.assertEqual(v["release"], extra["starts"]["31620"]["hippocampal"])
        self.assertEqual(v["fresh_sample"]["reset"]["changed_states"], 28)
