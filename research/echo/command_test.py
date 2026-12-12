"""E7 schedule and causality checks."""
from collections import Counter
from unittest import TestCase
from .command import PAIRS, PLACES, PRACTICE, SLOTS, TARGETS, WINDOW, schedule


class CommandTests(TestCase):
    def setUp(self):
        self.rows = list(schedule(7711))

    def test_isolated_demonstrations(self):
        rows = self.rows[:PRACTICE]
        self.assertEqual(len(rows),160)
        self.assertTrue(all(r[0]=="practice" for r in rows))
        groups = [rows[i:i+2] for i in range(0,len(rows),2)]
        self.assertEqual(Counter((a[3],b[3]) for a,b in groups),Counter({pair:8 for pair in PAIRS}))
        for i,(a,b) in enumerate(groups):
            self.assertEqual((a[1],b[1],a[2],b[2]),(i,i,0,1))
            self.assertEqual((a[4],b[4],a[5],b[5]),(600,WINDOW-600,False,True))
            self.assertNotEqual(a[3],"ret")
            self.assertNotIn((a[3],b[3]),TARGETS.values())

    def test_starts_and_endings_in_each_view(self):
        tests = self.rows[PRACTICE:]
        self.assertEqual(len(tests),144)
        for phase in PLACES:
            rows = [r for r in tests if r[0]==phase]
            self.assertEqual(Counter(r[3] for r in rows if not r[2]), Counter(dict.fromkeys(TARGETS,2)))
            for trial in range(8):
                block = rows[trial*SLOTS:(trial+1)*SLOTS]
                target = TARGETS[block[0][3]]
                self.assertEqual(target[-1],"ret")
                self.assertTrue(all(pair in PAIRS for pair in zip(target,target[1:])))
                self.assertEqual(tuple(r[3] for r in block),target+(None,)*(SLOTS-len(target)))
                self.assertEqual([(r[1],r[2],r[4],r[5]) for r in block],
                                 [(trial,i,WINDOW,i==SLOTS-1) for i in range(SLOTS)])
        self.assertNotEqual(self.rows,list(schedule(7713)))
