"""Preserve rule selection, delayed weight publication and matched black controls."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest import TestCase, skipUnless

from . import audit_visual_rules as audit
from . import visual_rules as study
from .__main__ import execute, setup
from .model import executable
from .rules_demo import evaluate

BINARY = executable().with_name("visual_placement")


class DelayedWeights(TestCase):
    def test_schedule_and_cli_are_explicit(self):
        for key, spec in study.designs().items():
            k, mode, rule = key.split("_")
            self.assertEqual(
                study.base.request(31650, spec),
                audit.job(31650, k, mode == "on", rule.capitalize()),
            )
        self.assertEqual(study.SEEDS, list(audit.SEEDS))
        args = setup().parse_args(
            ["rules", "--neuromodulation", "--architecture", "cortical", "--rule", "pair"]
        )
        self.assertTrue(args.neuromodulation)
        self.assertEqual(args.rule, "pair")
        with self.assertRaisesRegex(ValueError, "sensory_model.build"):
            evaluate(Path("no-visual-program"))
        for arguments in (
            {"architecture": "both"},
            {"rule": "wrong"},
            {"neuromodulation": 1},
            {"seed": True},
            {"seed": 2**64},
        ):
            with self.subTest(kwargs=arguments), self.assertRaises(ValueError):
                evaluate(Path(__file__), **arguments)

    def test_independent_criteria_for_signal_and_weights(self):
        rows = {}
        for i in range(24):
            rows[i] = {}
            for name in study.designs():
                rows[i][name] = {
                    "matched": 1,
                    "tags": 10,
                    "changed": int(name.endswith("_pair")),
                    "rest": (50 if i < 20 and name.endswith("_on_three") else 0),
                    "rest_cleared": 0,
                    "rest_spikes": 0,
                    "rest_signals": 0,
                    "rest_untagged": 0,
                }
        self.assertEqual(audit.judgments(rows), study.decision(rows))
        self.assertTrue(
            all(v["passed"] for group in study.decision(rows).values() for v in group.values())
        )
        for field in ("rest_cleared", "rest_untagged", "rest_spikes", "rest_signals", "rest"):
            modified = deepcopy(rows)
            modified[19]["cortical_on_three"][field] = 1
            self.assertEqual(audit.judgments(modified), study.decision(modified))
            self.assertFalse(study.decision(modified)["cortical"]["delayed"]["passed"])

    @skipUnless(BINARY.is_file(), "build visual_placement first")
    def test_three_factor_without_field_keeps_tags_and_no_published_change(self):
        k = "hippocampal_off_automatic"
        seed = 31650
        spec = study.designs()[k]
        z = study.capture(BINARY, seed, spec)["response"]
        task = audit.job(seed, "hippocampal", False, "Automatic")
        self.assertEqual(study.outcomes(z), audit.summarize(z, task, Counter()))
        a = z["assay"]
        self.assertEqual(a["rule"], "Three")
        self.assertEqual(a["weights"], z["initial"])
        self.assertEqual(len(a["tags"]), 703)
        self.assertEqual(a["cleared"]["tags"], [])
        self.assertEqual(a["kept"]["trials"], a["cleared"]["trials"])
        for field in ("tag", "clock", "motor", "input", "signal", "contact"):
            bad = deepcopy(z)
            assay = bad["assay"]
            if field == "tag":
                assay["tags"][0][2] = 2500001
            elif field == "clock":
                assay["cleared"]["rest"][0]["end"] += 1
            elif field == "motor":
                assay["kept"]["trials"][4]["keys"] = [999]
            elif field == "input":
                assay["history"][1]["input"] += 1
            elif field == "signal":
                assay["signals"] = [[770, 1065353216]]
            else:
                bad["graph"]["edges"][0][3] = 0
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit.summarize(bad, task, Counter())

    @skipUnless(BINARY.is_file(), "build visual_placement first")
    def test_default_command_and_silent_window_boundaries(self):
        v = execute(setup().parse_args(["rules"]))
        self.assertEqual(v["requested_rule"], "automatic")
        self.assertEqual(v["active_rule"], "Three")
        self.assertEqual(v["counts"]["tags"], 703)
        self.assertEqual(v["counts"]["rest"], 0)
        self.assertEqual([w["pause_ms"] for w in v["pause"]], list(range(150, 601, 50)))
