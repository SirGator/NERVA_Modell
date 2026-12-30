from copy import deepcopy
from unittest import TestCase

import numpy as np

from .audit_competition import check
from .competition_confirmation import LEVELS, designs, key
from .temporal import same_config
from .temporal_confirmation import comparison
from .temporal_replay import relay, wiring


class Competition(TestCase):
    def test_only_output_strength_changes_in_cut(self):
        plan = designs()
        self.assertEqual(len(plan), 16)
        ref = deepcopy(plan["paired"])
        ref["config"]["competition"]["inhibition"] = 0.0
        self.assertEqual(ref, plan["cut"])
        for t in LEVELS:
            ref["config"]["threshold"] = t / 100
            self.assertEqual(plan[key(t)], ref)
        self.assertTrue(same_config({"c": [0.75]}, {"c": [0.75000006]}))
        self.assertFalse(same_config({"c": [True]}, {"c": [1]}))
        self.assertFalse(same_config({"c": 0.5}, {"c": float("nan")}))

    def test_cut_removes_suppression_at_same_presynaptic_state(self):
        field = np.zeros((1, 128))
        field[:, 4:8] = 1
        gates = np.zeros((1, 32))
        gates[:, :8] = 1
        gates[:, 24:] = 1
        decay, _ = wiring(112)

        def transmitted(name):
            result = relay(designs()[name]["config"], decay, {2401: field}, {7401: gates})
            return int(result.get(7701, np.zeros(1)).sum())

        self.assertEqual(transmitted("paired"), 0)
        self.assertEqual(transmitted("cut"), 4)

    def test_counterfactual_threshold_estimate_and_corruption(self):
        values = [1.0, 0.5, 0.0] * 12
        cases = {
            i: {"paired": {"new": {"full": v}}, "best": {"new": {"full": 0.0}}}
            for i, v in enumerate(values)
        }
        result = comparison(cases, "new", "full", ["best"])
        check(result, values)
        with self.assertRaises(ValueError):
            check(result | {"above_minimum": 36}, values)
        with self.assertRaises(ValueError):
            check(result, values[1:])
