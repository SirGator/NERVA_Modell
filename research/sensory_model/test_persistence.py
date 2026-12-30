from unittest import TestCase

import numpy as np

from sensory_organization.temporal_replay import prediction_crossings

from . import audit_return_curve, return_curve
from .audit_persistence import STEPS, distance, equal
from .budget_replay import identical, verify_series
from .memory_trace import difference, magnitude
from .persistence import TIMES, designs, request


class LongTraining(TestCase):
    def test_return_forks_keep_absolute_steps_and_never_advance_the_main_sequence(self):
        self.assertEqual(list(return_curve.COUNTER), audit_return_curve.COUNTER)
        self.assertEqual(return_curve.BACK, audit_return_curve.STEPS)
        for w in (0, 1):
            reference = None
            for spec in designs().values():
                setup = request(31050, w, spec)
                previous = 0
                for step, prefix, branch in return_curve.commands(setup):
                    end = 96 + step
                    self.assertEqual(prefix["lessons"], setup["lessons"][previous:end])
                    self.assertEqual(prefix["probes"], branch["probes"])
                    self.assertEqual(prefix["observe"], [])
                    self.assertEqual(branch["observe"], [end + t for t in (72, 84, 96, 108)])
                    self.assertEqual(branch["lessons"], setup["lessons"][4704:4824])
                    if reference is None:
                        reference = branch["lessons"]
                    self.assertEqual(reference, branch["lessons"])
                    previous = end
        with self.assertRaises(ValueError):
            list(return_curve.commands({"lessons": list(range(4823))}))
        trial = {"lessons": [{}], "observe": []}
        with self.assertRaisesRegex(ValueError, "absolute"):
            return_curve.verify(trial, {"boundaries": [{"step": 1}]}, 192)
        for intervention in ("retrieval", "exchange"):
            with self.assertRaisesRegex(ValueError, "unapproved"):
                return_curve.verify(trial, {intervention: None}, 192)

    def test_equal_totals_do_not_hide_changes_of_identity(self):
        row = {
            "scores": {k: {"96": {"72": {"correct": v}}} for k, v in (("x", 3), ("y", 5))},
            "different": {"x": {"96": {"72": [0, 11]}}},
        }
        counts = return_curve.aggregate([row], "x", "y", "96", "72")
        self.assertEqual(
            counts,
            {
                "previous": 2,
                "control": 2,
                "gained": 1,
                "lost": 1,
                "positive": 0,
                "negative": 0,
                "different_pairs": 1,
                "different_trials": 11,
            },
        )

    def test_interference_dose_and_return_are_matched(self):
        self.assertEqual(list(TIMES), STEPS)
        self.assertEqual(TIMES[-1], 4896)
        for w in (0, 1):
            trials = {k: request(31050, w, s) for k, s in designs().items()}
            self.assertEqual(len(trials["rule"]["probes"]), 157)
            for a, b in (("rule", "opposite"), ("motor", "alternate")):
                x, y = trials[a], trials[b]
                self.assertEqual(x["observe"], list(TIMES[:-1]))
                self.assertEqual(x["probes"], y["probes"])
                self.assertEqual(x["lessons"][96:], y["lessons"][96:])
                self.assertNotEqual(x["lessons"][:96], y["lessons"][:96])
            self.assertEqual(trials["rule"]["lessons"][-192:], trials["motor"]["lessons"][-192:])

    def test_projection_is_signed_and_zero_has_no_direction(self):
        x = np.array([1.0, 2.0, -2.0, 0.0])
        for z in (x / 2, -x / 4, np.zeros_like(x), np.array([0.0, 1.0, 1.0, 2.0])):
            equal(magnitude(x, z), distance(list(x), list(z)))
        self.assertEqual(magnitude(x, -x / 4)["projection"], -0.25)
        self.assertIsNone(magnitude(x, np.zeros_like(x))["cosine"])
        self.assertEqual(magnitude(x, np.array([0.0, 1.0, 1.0, 2.0]))["cosine"], 0)
        with self.assertRaises(ValueError):
            magnitude(np.zeros_like(x), x)

    def test_even_one_rounding_unit_of_difference_is_counted(self):
        a = np.full((3, 4096), 0.001, dtype=np.float32)
        b = a.copy()
        b[0, 6] = np.nextafter(b[0, 6], np.float32(0))
        self.assertEqual(np.count_nonzero(difference(a, b)), 1)
        with self.assertRaises(ValueError):
            identical([v.reshape(32, 128).T for v in a], b, exact=True)
        for steps in ([1, 1], [2, 1], [0, 2], [1, 3]):
            with self.assertRaises(ValueError):
                verify_series({"training": [{}] * 3, "trajectory": [{"step": i} for i in steps]})

    def test_each_probe_inherits_the_charge_of_its_own_previous_lesson(self):
        inputs = np.array([[0.4, 0.15], [0.9, 0.18], [0.2, 0.9], [0.1, 0.3]])
        snapshots = {1: {}, 2: {}}
        prediction_crossings({7301: inputs}, 0.5, 3, snapshots=snapshots)
        self.assertTrue(np.allclose(snapshots[1]["voltage"], [0.4, 0.15]))
        self.assertTrue(np.allclose(snapshots[2]["voltage"], [0, 0.18]))
        for pos in snapshots:
            charge = {}
            prediction_crossings({7301: inputs[:pos]}, 0.5, pos, probe_charge=charge)
            for field in ("voltage", "time"):
                np.testing.assert_array_equal(snapshots[pos][field], charge[field])
