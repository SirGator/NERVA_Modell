"""Checks of the experimental contrasts and local MM rule used in H186."""
import unittest
import numpy as np

from . import spacing_study as lab
from .spacing_replay import excitation
from .spacing_audit import controls, summary


class Spacing(unittest.TestCase):
    def test_schedule(self):
        cases = list(lab.schedule())
        self.assertEqual(len(cases), 48)
        self.assertEqual({(c.arm,c.task,c.cue) for c in cases},
                         {(a,t,q) for a in lab.ARMS for t in range(78,86) for q in "pz"})
        for t in (70,71,72,73,78,79,80,81):
            word = "Then" if t < 78 else "Also"
            self.assertEqual(lab.desk.TASKS[t].replace(word,word+"  "), lab.desk.TASKS[t+4])

    def test_reversal(self):
        rows = []
        for arm in lab.ARMS:
            for task,cue,again in lab.lessons(arm):
                for i in range(6):
                    rows.append(dict(arm=arm,task=task,cue=cue,slot=i,
                                     external=lab.lab.teacher(cue,again,i),
                                     sensor=(task,i == 3 and again)))
        self.assertEqual(controls(rows)["taps"],24)
        rows[-1]["sensor"] = None
        with self.assertRaises(ValueError):
            controls(rows)

    def test_majority(self):
        z = np.arange(5,dtype=np.int64)
        self.assertEqual(excitation(z,4,"majority")[0].tolist(),[0,0,0,1,1])
        self.assertEqual(excitation(z,4,"signed")[0].tolist(),[0,1,2,3,4])
        self.assertEqual(excitation(z[:1],0,"majority")[0].tolist(),[0])

    def test_interaction(self):
        groups = [dict(arm=a,base=b,cue=q,hits=4 if (a,b) in (("NN",78),("WW",82)) else 3)
                  for a in lab.ARMS for b in lab.BASES for q in "pz"]
        self.assertEqual(summary(groups)["complete"],4)
        self.assertEqual(summary(groups)["hits"],4)
        for g in groups:
            g["hits"] = 4
        self.assertEqual(summary(groups)["complete"],0)
        with self.assertRaises(ValueError):
            summary(groups[:-1])
