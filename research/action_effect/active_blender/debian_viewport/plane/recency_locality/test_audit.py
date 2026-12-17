import unittest

import numpy as np

from . import audit


class LocalityAuditTests(unittest.TestCase):
    def test_terminal_component_and_repeat_are_different_measures(self):
        a, b, c, d = (0, 0), (0, 1), (1, 1), (1, 0)
        scores = audit.recurrence([a, b, a, b, c, d, c, c])
        self.assertEqual(scores["views"], 4)
        self.assertEqual(scores["moves"], 6)
        self.assertEqual(scores["movement_edges"], 5)
        self.assertEqual(scores["repeated_movement_edges"], 1)
        self.assertEqual(scores["move_returns"], 3)
        self.assertEqual(scores["terminal_scc"], 2)
        self.assertEqual(scores["last_32_in_terminal_scc"], 4)

    def test_same_state_cut_can_make_an_untried_effective_choice_early(self):
        shared = {"prepared_us": [15001, 15081, 15161, 15241],
                  "forecast": [[], [], [], []], "ready_us": [None] * 4,
                  "trace_copy": [], "trace_latches": [], "outcome": {}}
        intact = shared | {"action": 1, "quorum_us": [35001, 19081, None, None]}
        cut = shared | {"action": 0, "quorum_us": [19001, 19081, None, None]}
        exits = [((-1, 0), True), ((1, 0), False), ((0, 0), False), ((0, 0), False)]
        scores = audit.compare_cut((intact, cut), exits, (0, 0), {})
        self.assertEqual(scores["new_early_rescued"], 1)
        self.assertEqual(scores["novel_choice_intact"], 0)
        self.assertEqual(scores["novel_choice_cut"], 1)

    def test_inhibition_uses_only_active_features_at_their_native_attenuation(self):
        weights = np.zeros((4, audit.N_FEATURES), dtype=np.float32)
        weights[1, 0], weights[1, -1] = 0.003, 0.005
        captured = audit.masses(weights, np.array([0]))
        self.assertAlmostEqual(float(captured[1]), 0.003 * float(audit.ATTENUATION[0]), places=8)
        self.assertEqual(np.count_nonzero(captured), 1)
        self.assertEqual(np.count_nonzero(audit.masses(weights, np.array([], dtype=int))), 0)


if __name__ == "__main__":
    unittest.main()
