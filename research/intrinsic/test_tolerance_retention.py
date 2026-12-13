"""H279. History, timing, terminal outcome and pending copy controls."""
import unittest
from .tolerance_retention import PORTS, compare, outcome, replay


def sequence():
    values = [[] for _ in range(17)]
    values[1:4] = [["l"],["s"],["ret"]]
    values[9:12] = [["l"],["s"],["ret"]]
    return [dict(slot=i,sensor=i,sent=s,net=dict(keys=s if i else ["p"]),
                 role="own" if i else "preview",executed=values[i-1] if i else [])
            for i,s in enumerate(values)]


def window(sent, optical=()):
    return dict(sent=sent, optical=optical, passed=sent,relay=sent,decoder=sent,
                channels={k:dict(spikes=[1] if sent==[k] else []) for k in PORTS})


class Retention(unittest.TestCase):
    def test_only_own_feedback_after_preview(self):
        rows=sequence()
        copies=[]
        def ask(i, pending):
            copies.append(pending)
            return rows[i]["net"] if i!=9 else dict(keys=["x"])
        got=replay.collect(rows,ask,False)
        self.assertEqual(len(got),10)
        self.assertEqual(copies[:5],[[],[],["l"],["s"],["ret"]])

    def test_missing_effect_not_a_negative_observation(self):
        rows=sequence()
        events=[window(r["sent"]) for r in rows[:9]]+[window(["x"])]
        result=outcome(rows,events,True)
        self.assertEqual(result["deviation"],9)
        self.assertIsNone(result["observed_l"])
        self.assertTrue(result["first_intact"])
        self.assertFalse(result["previous_hit_retained"])
        with self.assertRaises(ValueError):
            outcome(rows,events+[window([])],True)

    def test_full_action_history(self):
        batch=sequence()
        events=[window(r["sent"],["l"] if i==10 else []) for i,r in enumerate(batch)]
        self.assertTrue(outcome(batch,events,True)["previous_hit_retained"])
        self.assertTrue(outcome(batch,events,True)["observed_l"])
        self.assertFalse(outcome(batch,events,False)["previous_hit_retained"])
        events[-1]=window(["x"])
        self.assertFalse(outcome(batch,events,True)["comparable"])

    def test_first_motor_tick(self):
        a,b = [window([]),window(["l"])],[window([]),window([])]
        self.assertEqual(compare(a,b)["motor_tick"],1)
        a[1]["channels"]["l"]["spikes"]=[0]
        with self.assertRaises(ValueError):
            compare(a,b)


if __name__=="__main__":
    unittest.main()
