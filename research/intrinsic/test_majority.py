"""H183. Tests use synthetic contacts, test cases and sequences, without a guest."""
from collections import Counter
import unittest

import numpy as np
from observatory import instruction
from . import majority_study as lab, majority_course as course, majority_audit as audit
from .local_pattern import Contacts


class Experiment(unittest.TestCase):
    def test_strict_contact_majority(self):
        model = Contacts()
        model.w[0,:50] = 4
        model.w[1,:51] = 1
        model.w[2,100:] = 3
        for width in (0,81,93,99,100,101,104,107,216,1024):
            active = list(range(width))
            hits = course.local_z(model,active,"AA")
            bit = course.local_z(model,active,"MM")
            self.assertEqual(hits.dtype, np.int64)
            self.assertEqual(bit.dtype, np.int64)
            self.assertEqual(hits[0], min(50,width))
            self.assertEqual(bit[0], int(0 < width < 100))
            self.assertEqual(bit[1], int(0 < width < 102))
            np.testing.assert_array_equal(bit, 2*hits > width)
            np.testing.assert_array_equal(bit, course.local_z(model,active[::-1],"MM"))
        with self.assertRaises(ValueError):
            course.local_z(model,[0],"unregistered")

    def test_counterbalanced_inputs(self):
        cases = list(lab.schedule())
        self.assertEqual(lab.END, 33840)
        self.assertEqual(Counter((c.arm,c.task,c.cue) for c in cases),
                         Counter((a,t,h) for a in ("AA","MM") for t in range(62,70) for h in "pz"))
        for j,c in enumerate(cases):
            self.assertEqual(c.arm, ("AA","MM","MM","AA")[j//8])
            self.assertEqual((c.part,c.gate,c.count), (j//16*8+j%8,2,6))
            self.assertEqual(lab.new_scene("tests",j), j%4 == 0)
            self.assertEqual([c.external(s) for s in range(6)], [[c.cue],["backspace"],[],[],[],[]])
        self.assertEqual(Counter((c.task,c.cue) for c in cases[::2]),
                         Counter((t,h) for t in range(62,70) for h in "pz"))
        with self.assertRaises(ValueError):
            list(lab.runs("train"))
        for i in lab.desk.INDICES:
            phrase = lab.desk.TASKS[i]
            self.assertNotIn(phrase, lab.desk.OLD)
            for fresh in (False,True):
                plan = [keys for keys,_ in lab.desk.plan(i,fresh)]
                prefix = [] if fresh else [["ctrl","u"]]
                self.assertEqual(plan, prefix+[["alt","tab"],["ctrl","a"],*instruction.keypresses(phrase),
                                                ["ctrl","s"],["alt","tab"]])

    def test_compare_to_first_difference(self):
        study = dict(predictions={a:{str(t):[t]*29 for t in range(62,70)} for a in lab.ARMS})
        seq = [[dict(trial=j,image=0,sensor=1,external=c.external(i),executed=[],sent=[],
                     net=dict(dendritic=dict(current=[c.task]*29))) for i in range(6)]
               for j,c in enumerate(lab.schedule())]
        seq[0][2]["sent"] = ["p"]
        seq[0][3]["sensor"] = 2
        report = audit.compare(study,seq)
        self.assertEqual(len(report["currents"]),32)
        self.assertEqual(Counter(p["checked"] for p in report["paired"]),{3:1,6:15})
        seq[0][2]["sensor"] = 3
        with self.assertRaisesRegex(ValueError,"input history"):
            audit.compare(study,seq)
        seq[0][1]["net"]["dendritic"]["current"][0] += 1
        with self.assertRaisesRegex(ValueError,"forecast"):
            audit.compare(study,seq)
