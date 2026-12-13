import unittest
from unittest.mock import patch

from . import wait_intervention as w


class WaitInterventionTest(unittest.TestCase):
    def test_selective_intervention_and_ties(self):
        currents = [-5, -12, 0, 7]+[1]*(w.K-4)
        self.assertEqual(w.intervene(currents, 1, "target")[:4], [-5, 0, 0, 7])
        self.assertEqual(w.intervene(currents, 1, "others")[:4], [0, -12, 0, 7])
        self.assertEqual(w.intervene(currents, 1, "all")[:4], [0, 0, 0, 7])
        self.assertEqual(w.intervene(currents, 2, "fast")[:4], [-5, -12, -1, 7])
        self.assertEqual(w.intervene(currents, 2, "target"), currents)
        self.assertEqual(currents[:4], [-5, -12, 0, 7])
        with self.assertRaises(ValueError):
            w.intervene(currents, 1, "fast")

    def test_motor_input_excludes_semantic_fields_and_proposal(self):
        row = dict(task=63, cue=["p"], arm="MM", sent=["p"], executed=[],
                   net=dict(keys=["p"], bins=[dict(motor_arrivals=[1], copy=[False], motor=[0])],
                            local=dict(fired=[3], active=[1])))
        self.assertEqual(w.inputs(row), dict(executed=[], net=dict(local=dict(fired=[3]),
                                              bins=[dict(motor_arrivals=[1], copy=[False])])))

    def setUp(self):
        self.states = list(range(7))
        self.observed = [dict(key=None)]*6
        self.currents = [[-9]*w.K for _ in range(6)]

    def replay(self, mode, slots):
        return w.replay(self.states, self.observed, None, list(range(6)), self.currents, 0, mode, slots)

    def test_closed_proposal_and_first_divergence(self):
        seen = []

        def transition(state, exe, frame, values, port):
            seen.append((state, frame, values[port]))
            return state+10, [], dict(key="a")

        with patch.object(w, "step", transition):
            result = self.replay("target", [1])
        self.assertEqual(seen, [(1, 1, 0), (11, 2, -9)])
        self.assertEqual(result["difference"], 2)
        self.assertEqual(result["first"], "a")
        self.assertEqual(result["edits"], [dict(slot=1, ports=[0])])
        self.assertEqual(len(result["records"]), 3)

    def test_no_intervention_when_current_is_zero(self):
        self.currents[1][0] = 0
        with patch.object(w, "step", side_effect=AssertionError("unexpected step")):
            result = self.replay("target", [1])
        self.assertEqual(result["records"], self.observed)
        self.assertIsNone(result["difference"])
        self.assertEqual(result["edits"], [])

    def test_later_divergence_after_same_released_key(self):
        self.observed[2] = dict(key="a")

        def transition(state, exe, frame, values, port):
            return state+1, [], dict(key="a" if frame in (2, 4) else None)

        with patch.object(w, "step", transition):
            result = self.replay("all", range(6))
        self.assertEqual(result["first"], "a")
        self.assertEqual(result["difference"], 4)
        self.assertEqual(len(result["records"]), 5)

    def test_mismatch_in_frozen_endpoint_is_rejected(self):
        record = dict(key=None)
        with patch.object(w, "step", return_value=(1, [dict(motor=[0])], record)):
            row = dict(net=dict(keys=[], bins=[dict(motor=[0])]))
            with self.assertRaisesRegex(ValueError, "endpoint"):
                w.reference(0, 2, None, [row], [None], [[0]*w.K], 0)
            row["net"]["bins"][0]["motor"][0] = 1
            with self.assertRaisesRegex(ValueError, "tick"):
                w.reference(0, 1, None, [row], [None], [[0]*w.K], 0)


if __name__ == "__main__":
    unittest.main()
