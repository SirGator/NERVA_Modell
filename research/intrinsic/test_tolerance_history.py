"""H278. Synthetic precision and time-order checks."""
import unittest
from .tolerance_history import Input, Memory, P, L, trace


def point(d=None, optical=(), cell=P):
    return Input(((cell,d),) if d is not None else (), optical)


def confirmed(memory, d, policy="raw"):
    return trace(memory, [point(d), point(optical=(P,))], policy)


class LocalHistory(unittest.TestCase):
    def test_equal_observations_and_unbounded_start(self):
        m = Memory()
        self.assertTrue(m.allowed(P,100))
        confirmed(m,7)
        self.assertTrue(m.allowed(P,100))
        confirmed(m,7)
        self.assertTrue(m.allowed(P,7))
        self.assertFalse(m.allowed(P,8))
        self.assertTrue(m.allowed(L,8))

    def test_order_statistic_and_stability_at_small_values(self):
        m = Memory()
        for d in (4,2,7,9,3,6):
            confirmed(m,d)
        self.assertEqual(m.best[P],[9,7])

    def test_lag_and_no_rollover(self):
        seq = [point(2,(L,)), point(6,(P,)), point(4,(),L)]
        for lag,want in ((0,[6]),(1,[2]),(2,[])):
            m = Memory(lag)
            trace(m, seq)
            self.assertEqual(m.best[P],want)
            self.assertEqual(m.best[L],[])
        m = Memory(2)
        trace(m, [point(2),point(),point(optical=(P,))])
        self.assertEqual(m.best[P],[2])

    def test_pending_continues_across_measurement_blocks(self):
        m = Memory()
        trace(m,[point(8)])
        resp = trace(m,[point(7,(P,)),point(10,(P,))])
        self.assertEqual([e["source"] for e in resp["confirmations"]],[-1,0])
        self.assertEqual(m.best[P],[8,7])
        self.assertFalse(resp["votes"][-1]["admitted"])

    def test_withheld_same_event_twice(self):
        for mode,want in (("raw",[9,9]),("admitted",[4,4]),("frozen",[4,4])):
            m = Memory()
            confirmed(m,4)
            confirmed(m,4)
            for _ in range(2):
                result = confirmed(m,9,mode)
                self.assertFalse(result["votes"][0]["admitted"])
            self.assertEqual(m.best[P],want)
            self.assertEqual(m.allowed(P,9),mode=="raw")

    def test_simultaneous_inputs_are_local(self):
        m = Memory()
        seq = [Input(((L,3),(P,24)),()),point(optical=(L,))]
        trace(m,seq)
        self.assertEqual(m.best[L],[3])
        self.assertEqual(m.best[P],[])


if __name__ == "__main__":
    unittest.main()
