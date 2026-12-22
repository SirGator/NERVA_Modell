from pathlib import Path
import unittest
from unittest.mock import patch

from . import motion_order
from .motion_order import reversals


class MotionOrderTests(unittest.TestCase):
    def test_isolated_and_consecutive_reversals(self):
        self.assertEqual(reversals([]), (0, 0, 0))
        self.assertEqual(reversals([(1, 0), (-1, 0), (0, 2), (0, -2)]), (2, 0, 1))
        self.assertEqual(reversals([(1, 0), (-1, 0), (1, 0), (-1, 0)]), (3, 3, 3))

    def test_opposite_directions_at_different_distances_do_not_return(self):
        self.assertEqual(reversals([(10, 0), (-4, 0)]), (0, 0, 0))

    def test_full_sealed_recording_includes_its_last_movement(self):
        rows = [{"t": 1}, {"t": 3}]
        actions = [
            {"origin": "neuronal", "type": "abs", "t": 2, "values": [1, 0]},
            {"origin": "neuronal", "type": "abs", "t": 4, "values": [0, 0]},
        ]
        folder = Path("sealed")
        with (patch.object(motion_order.audit_task, "recorded_inputs",
                           return_value=({"parent": "parent"}, rows, actions)) as inputs,
              patch.object(motion_order.audit_task, "audit", return_value={"position_changes": 2}),
              patch.object(motion_order.journal, "validated", return_value={"pointer": [0, 0]})):
            report = motion_order.analyze(folder, through=None, chunk=2, permutations=20, seed=54)

        inputs.assert_called_once_with(folder, None)
        self.assertEqual(report["windows"], 2)
        self.assertEqual(report["intervals"][0]["moves"], 2)
        self.assertEqual(report["intervals"][0]["metrics"]["returns"]["observed"], 1)
