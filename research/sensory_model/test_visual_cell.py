"""Transferred responses must match the donor in timing and use untouched input histories."""

from collections import Counter
from pathlib import Path
from unittest import TestCase, skipUnless

from sensory_organization.trials import read

from . import audit_visual_cell as audit
from . import visual_cell as study
from .__main__ import execute, setup
from .cohort import records
from .model import executable

BINARY = executable().with_name("visual_placement")
DATA = Path(__file__).parent / "results"


class Transfer(TestCase):
    def test_reciprocal_comparison_classifies_time_and_simultaneity(self):
        def row(n):
            return {
                "core": [[768, n], [770, 20]],
                "motor": [],
                "keys": [],
                "input": 3,
                "start": 1,
                "end": 50,
            }

        a = [row(20)] * 5
        b = [row(21)] * 3 + [row(20)] * 2
        y = [row(k) for k in (21, 20, 22, 22, 20)]
        y[-1]["core"].reverse()
        result = study.score(a, b, y)
        self.assertEqual(result["core_eligible"], 3)
        for k in ("recipient", "donor", "new", "other"):
            self.assertEqual(result["core_" + k], 1)
        self.assertEqual(result["donor_mismatch"], 3)
        self.assertEqual(result["recipient_mismatch"], 3)
        self.assertEqual(result, audit.classify(a, b, [*y[:-1], row(20)]))
        y[0]["input"] = 4
        with self.assertRaises(ValueError):
            study.score(a, b, y)

    def test_overall_change_and_number_of_starts_must_both_pass(self):
        def outcome(n, amount):
            starts = {}
            for i in range(24):
                a = {"core_eligible": 10, "core_donor": amount if i < n else 0}
                b = {"core_eligible": 10, "core_donor": 0}
                values = {}
                for recipient, _ in study.ROUTES:
                    values[f"fresh_{recipient}_all"] = {"donor_mismatch": 0}
                    values[f"fresh_{recipient}_intrinsic"] = a | {"recipient_mismatch": 0}
                    values[f"observed_{recipient}_intrinsic"] = {"recipient_mismatch": 0}
                    values[f"fresh_{recipient}_voltage"] = b
                starts[str(i)] = {k: values for k in study.designs()}
            self.assertEqual(study.decision(starts), audit.decide(starts))
            return study.decision(starts)["reset"]["passed"]

        self.assertTrue(outcome(12, 2))
        self.assertFalse(outcome(11, 3))
        self.assertFalse(outcome(23, 1))

    def test_archive_has_bit_exact_controls(self):
        def hippocampal(path):
            rows = records(path)
            next(rows)
            return next(rows)

        old = hippocampal(audit.release.PARENT)
        extra = hippocampal(audit.POOLS)
        trial = hippocampal(DATA / "visual-cell.jsonl.xz")
        x = trial["records"]
        spec = study.designs()["hippocampal"]
        study.check(31620, spec, x)
        obs = study.outcomes(x["cells"], old["records"]["response"], extra["records"]["panels"])
        self.assertEqual(obs, audit.replay(trial, old, extra, 31620, "hippocampal", Counter()))
        for part in ("voltage", "threshold", "motor", "all"):
            plan = x["cells"]["fresh"]["frozen"][part]
            values = plan["states"][0][1]
            values[0] ^= 1
            with self.subTest(part=part), self.assertRaises(ValueError):
                study.check(31620, spec, x)
            with self.subTest(part=part), self.assertRaises(ValueError):
                audit.replay(trial, old, extra, 31620, "hippocampal", Counter())
            values[0] ^= 1
        x["pools"] = "0" * 64
        with self.assertRaises(ValueError):
            audit.replay(trial, old, extra, 31620, "hippocampal", Counter())

    @skipUnless(BINARY.is_file(), "build visual_placement first")
    def test_individual_case_reproduces_all_three_archives(self):
        args = setup().parse_args(
            [
                "placement",
                "--architecture",
                "hippocampal",
                "--transfer-cells",
                "--view",
                "base",
                "--letter",
                "g",
            ]
        )
        actual = execute(args)["profiles"]["hippocampal"]
        for code, key in (
            ("cell", "cell_transfer"),
            ("placement", "counts"),
            ("release", "release"),
        ):
            x = read(DATA / f"visual-{code}-estimates.json.gz")
            self.assertEqual(actual[key], x["starts"]["31620"]["hippocampal"])
        for case in actual["cell_sample"].values():
            self.assertEqual(case["voltage"]["core"], "recipient")
            self.assertEqual(case["intrinsic"]["core"], "donor")
