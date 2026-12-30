from copy import deepcopy
from unittest import TestCase

from .audit_exchange_confirmation import paired
from .budget_replay import verify
from .exchange import BANKS, PAIRS, designs, inspect_boundary, request
from .exchange_cases import compare
from .exchange_confirmation import SEEDS, comparisons, effects


class ProjectionExperiment(TestCase):
    def test_equal_totals_can_hide_a_gain_and_a_loss(self):
        trial = {k: {"96": {"correct": 5, "internal": 3, "transfer": 7}} for k in designs()}
        trial["opposite-prediction"]["96"] = {"correct": 3, "internal": 5, "transfer": 6}
        result = compare({"starts": {"0": trial}})
        self.assertEqual(
            result["opposite-prediction"],
            {
                "gained": 1,
                "lost": 1,
                "motor_only": 1,
                "internal_only": 1,
                "both": 1,
                "diff_correct": 2,
                "diff_internal": 2,
                "diff_transfer": 1,
            },
        )

    def test_only_demonstrations_change_between_histories(self):
        for w in range(2):
            trials = {k: request(31000, w, spec) for k, spec in designs().items()}
            self.assertEqual(len(trials), 16)
            for pair in PAIRS:
                a, b = (trials[k] for k in pair)
                self.assertEqual(a["observe"], [96, 288, 360, 384])
                self.assertEqual(len(a["lessons"]), 432)
                self.assertEqual(a["lessons"][96:], b["lessons"][96:])
                self.assertNotEqual(a["lessons"][:96], b["lessons"][:96])
                self.assertEqual(a["probes"], b["probes"])
                for i, k in enumerate(pair):
                    other = trials[pair[1 - i]]
                    for bank, names in BANKS.items():
                        if k + "-" + bank not in trials:
                            self.assertIn(k, PAIRS[1])
                            self.assertIn(bank, ("gate", "prediction"))
                            continue
                        q = trials[k + "-" + bank].copy()
                        z = q.pop("exchange")
                        self.assertEqual(q, trials[k])
                        self.assertEqual(
                            z.pop("effects"), [u["effect"] for u in other["lessons"][:288]]
                        )
                        self.assertEqual({name for name, take in z.items() if take}, set(names))

    def test_exchange_is_explicit_and_local_to_the_selected_bank(self):
        req = {"exchange": {"gate": True, "prediction": False, "motor": False}}
        report = {
            "step": 288,
            "selected": [True, False, False],
            "changed": [1, 0, 0],
            "before": [[1, 2], [3, 4], [5, 6]],
            "source": [[1, 7], [3, 8], [5, 9]],
        }
        after = {"step": 288, "weights": [[1, 7], [3, 4], [5, 6]]}
        z = {"exchange": report, "trajectory": [{}, after]}
        inspect_boundary(req, z)
        with self.assertRaises(ValueError):
            inspect_boundary({}, z)
        with self.assertRaises(ValueError):
            verify(z)
        for key, value in (
            ("step", 289),
            ("selected", [True, True, False]),
            ("changed", [2, 0, 0]),
        ):
            corrupt = deepcopy(z)
            corrupt["exchange"][key] = value
            with self.assertRaises(ValueError):
                inspect_boundary(req, corrupt)
        after["weights"][1][1] = 8
        with self.assertRaises(ValueError):
            inspect_boundary(req, z)

    def test_equal_weight_for_both_transfer_directions(self):
        counts = {
            "rule": 8,
            "rule-gate": 7,
            "opposite-gate": 2,
            "rule-prediction": 3,
            "opposite-prediction": 6,
            "rule-both": 0,
            "opposite-both": 8,
        }
        one = {k: {"96": {"correct": (1 << counts.get(k, 0)) - 1}} for k in designs()}
        v = effects(one)
        self.assertAlmostEqual(v["gate"], 3 / 36)
        self.assertAlmostEqual(v["prediction-gate"], 8 / 36)
        self.assertAlmostEqual(v["both"], 16 / 36)
        self.assertEqual(v["motor"], 0.0)
        starts = {str(n): one for n in SEEDS}
        x = {"starts": starts, "comparisons": comparisons(starts)}
        paired(x)
        x["comparisons"]["gate"]["mean"] += 0.01
        with self.assertRaises(ValueError):
            paired(x)
