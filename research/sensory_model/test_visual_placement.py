"""Cross the native VM, sensory rates and independent projection and action checks."""

from copy import deepcopy
from pathlib import Path
from unittest import TestCase, skipUnless

from . import audit_visual_placement as audit
from . import visual_placement as study
from .__main__ import execute, setup
from .model import executable
from .placement_demo import evaluate

BINARY = executable().with_name("visual_placement")


class Placement(TestCase):
    def test_command_validates_before_starting_the_vm(self):
        args = setup().parse_args(["placement", "--vm-binary", "absent-placement-binary"])
        with self.assertRaisesRegex(ValueError, "sensory_model.build"):
            execute(args)
        for kwargs in (
            {"architecture": "automatic"},
            {"letter": "im"},
            {"letter": ""},
            {"view": "new"},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                evaluate(Path(__file__), 31620, **kwargs)
        for n in (-1, 2**64, True, 1.5):
            with self.subTest(seed=n), self.assertRaises(ValueError):
                evaluate(Path(__file__), n)

    @skipUnless(BINARY.is_file(), "build visual_placement first")
    def test_command_reproduces_held_out_start_and_sample(self):
        from sensory_organization.trials import read

        args = setup().parse_args(
            [
                "placement",
                "--vm-binary",
                str(BINARY),
                "--architecture",
                "hippocampal",
                "--letter",
                "i",
                "--view",
                "bold",
            ]
        )
        result = execute(args)
        self.assertEqual(list(result["profiles"]), ["hippocampal"])
        expected = read(Path(__file__).parent / "results/visual-placement-estimates.json.gz")
        observed = result["profiles"]["hippocampal"]
        self.assertEqual(observed["counts"], expected["starts"]["31620"]["hippocampal"])
        self.assertEqual(
            observed["sample"]["learned"]["reference"],
            {
                "changed_contacts": 0,
                "core_spikes": 111,
                "motor_spikes": 69,
                "keys": [58, 70, 72, 77, 26],
            },
        )

    def test_registered_graph_and_lessons(self):
        self.assertEqual(study.SEEDS, list(audit.SEEDS))
        for seed in study.SEEDS:
            for profile, spec in study.designs().items():
                a = study.request(seed, spec)
                self.assertEqual(a, audit.job(seed, profile))
                self.assertEqual(len(a["pictures"]), 49)
                self.assertEqual(a["lessons"][-2:], [48, 48])
                self.assertEqual(set(a["lessons"][:-2]), {0, 1, 2, 3, 8, 9, 10, 11, 16, 17, 18, 19})

    def test_counted_keys_and_timing_ties(self):
        self.assertEqual(audit.keys([]), [])
        self.assertEqual(audit.keys([[8, 110], [9, 110], [71, 112]]), [71])
        self.assertEqual(audit.keys([[8, 110], [9, 109], [71, 112]]), [71, 9])
        self.assertEqual(audit.keys([[8, 110], [9, 109], [8, 111], [71, 112]]), [71, 8])
        self.assertEqual(audit.keys([[76, 110], [2, 109], [58, 112], [77, 112]]), [58, 77, 2])

    def test_thresholds_use_independent_starts_as_well_as_image_counts(self):
        def decisions(n):
            def values(i):
                gain = 4 if i < 15 else 2 if i < n else 0
                return {
                    "learned_rotate_visual": {"keys": gain},
                    "learned_rotate_inner": {"keys": 0},
                    "frozen_rotate_visual": {"keys": gain},
                    "frozen_rotate_inner": {"keys": 0},
                    "reset_5000": {"motor": 0},
                    "learning_5000": {"motor": 2 * gain},
                    "reset_100": {"core": gain},
                    "reset_1000": {"core": 0},
                }

            rows = {str(i): {k: values(i) for k in study.PROFILE} for i in range(24)}
            self.assertEqual(audit.judgments(rows), study.decide(rows))
            return study.decide(rows)

        self.assertTrue(all(v["passed"] for v in decisions(16).values()))
        self.assertFalse(decisions(15)["hippocampal_motor"]["passed"])
        self.assertFalse(decisions(15)["cortical_learned"]["passed"])
        self.assertTrue(decisions(15)["residual"]["passed"])

    @skipUnless(BINARY.is_file(), "build visual_placement first")
    def test_vm_replay_detects_wrong_contact_rate_key_or_interval(self):
        from collections import Counter

        seed = 31610
        spec = study.designs()["hippocampal"]
        task = audit.job(seed, "hippocampal")
        record = study.capture(BINARY, seed, spec)
        expected = study.outcomes(record["response"])
        actual = audit.replay({"records": record}, task, Counter())
        self.assertEqual(expected, actual)
        updated = record["response"]["learned"]["plans"]
        self.assertEqual(updated["reset_all"]["weights"], record["response"]["initial"])
        self.assertGreater(updated["reset_all"]["report"]["changed"], 0)
        self.assertEqual(expected["reset_5000"]["keys"], 0)
        m = deepcopy(updated["rotate_visual"])
        for name in ("keys", "input", "end", "weight"):
            variant = deepcopy(m)
            if name == "weight":
                variant["weights"][0] ^= 1
            else:
                variant["trials"][0][name] = [999] if name == "keys" else -2
            updated["rotate_visual"] = variant
            with self.subTest(field=name), self.assertRaises(ValueError):
                audit.replay({"records": record}, task, Counter())
