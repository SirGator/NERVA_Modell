"""H149. The laboratory must never send a demonstration through an own-key port."""
import unittest
from . import context_study as lab, context_audit as audit
from .trace_audit import score_trial


class Context(unittest.TestCase):
    def test_orders_balance_and_motor_counts(self):
        for arm,_,rows in lab.schedule("train"):
            mode,order = arm.split("-")
            self.assertEqual(len(rows),16)
            for i,c in enumerate("bnkq"):
                batch = rows[4*i:4*i+4]
                self.assertEqual([x[1] for x in batch],[[c]]*4)
                self.assertEqual("".join("AB"[x[0]-14] for x in batch),order)
                self.assertEqual(sum(r[2] for r in batch),2)
                self.assertEqual(sum(r[2] for r in batch if r[0]==14),
                                 dict(matched=2,crossed=0,mixed=1)[mode])
                self.assertTrue(all(not lab.teacher(cue,again,slot)
                                    for _,cue,again in batch for slot in (4,5)))

    def test_held(self):
        self.assertEqual(lab.AFTER,27696)
        self.assertEqual(len(list(lab.schedule("tests"))),120)
        for t,cue,demo in lab.tests():
            self.assertFalse(demo)
            if t >= 16:
                self.assertIn(cue,[["w"],["x"]])
            self.assertEqual([lab.teacher(cue,demo,i) for i in range(6)],
                             [cue,["backspace"] if cue else [],[],[],[],[]])

    def test_score_requires_exactly_one_and_visible(self):
        batch = [dict(trial=0,arm="x",task=14,slot=i,cue=["h"],sent=[],external=[],image="blank",
                      after="blank",sensor="dark",executed=[],net=dict(keys=[],motor=[0]*29)) for i in range(6)]
        batch[0].update(after="h",external=["h"])
        batch[1].update(image="h",external=["backspace"])
        audit.pictures(batch,False,False)
        self.assertTrue(score_trial(batch)["silent"])
        batch[5]["sent"] = ["h"]
        self.assertFalse(score_trial(batch)["once"])
        batch[5]["after"] = "h"
        self.assertTrue(score_trial(batch)["once"])
        batch[3]["sent"] = ["backspace"]
        self.assertFalse(score_trial(batch)["once"])
