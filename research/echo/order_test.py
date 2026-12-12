import unittest

from .order import ARMS,demonstrations,practice,units
from .order_score import compare,difference


class OrderTests(unittest.TestCase):
    def test_equal_counts_and_distinct_histories(self):
        schedules = set()
        for arm in ARMS:
            cues = demonstrations(arm)
            self.assertCountEqual(cues,["x","xx"]*6)
            shown = []
            practice(arm,12,lambda j,c,e:shown.append((c,e)))
            self.assertEqual(shown,[(c,"a" if c=="x" else "d") for c in cues])
            schedules.add(tuple(cues))
        self.assertEqual(len(schedules),8)
        self.assertEqual(sum(r[3] for r in units()),192)
        with self.assertRaises(ValueError):
            demonstrations("x4")

    def test_one_missing_repetition_blocks_the_whole_dose_only(self):
        values = [dict(seed=seed,branches={a:{t:dict(scores=dict(known=4))
                    for t in ("immediate","delayed")} for a in ARMS}) for seed in [7811,7813]]
        self.assertTrue(all(g["immediate"] for g in compare(values).values()))
        values[1]["branches"]["y2"]["immediate"]["scores"]["known"] = 3
        self.assertEqual(compare(values)["2"],dict(immediate=False,delayed=True))
        self.assertTrue(compare(values)["6"]["immediate"])
        with self.assertRaises(ValueError):
            compare([values[0]]*2)

    def test_absence_and_zero_are_distinct_for_topology(self):
        self.assertEqual(difference({1:0,2:.5},{2:.25,3:1}),
                         dict(only_one=2,changed=2,total=1.25,maximum=1))
