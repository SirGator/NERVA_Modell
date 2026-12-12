import unittest
from unittest.mock import patch

import numpy as np
from . import repeat_probe as replay
from .test_repeat_lesson import learn


class RepeatProbe(unittest.TestCase):
    def test_exact_contributions(self):
        x = np.arange(96).reshape(-1,1)
        z = x[::-1]
        q = np.array([18])
        d = learn(x,z)
        e = learn(np.concatenate((x,x)),np.concatenate((z,x)))
        ref = replay.coefficient(d)@(d.n*q-d.sx)
        weights,center = replay.difference(d,e,q,ref,np.array([0]))
        self.assertEqual(weights.item(),-8*ref.item())
        self.assertEqual(center.item(),0)
        with self.assertRaises(ValueError):
            replay.difference(d,e,q,ref,np.array([1]))

    def test_separate_time_and_learning(self):
        sample = [dict(arm="f",cue=c,task=t,changed=False,keys=[None]*3,signs=0)
                  for c in "wx" for t in (20,21,30,31,34,35,36,37)]
        sample[0]["keys"] = ["w",None,"w"]
        sample[-1]["keys"] = [None,"x","x"]
        sample[6]["keys"] = [None,None,"p"]
        with patch.object(replay.course,"ARMS",["f"]), patch("builtins.print"):
            r = replay.summarize(sample[::-1])["f"]
        self.assertEqual(r["counts"],dict(elapsed=2,learning=2,total=2))
        self.assertEqual(r["groups"]["w"],["CSSSSSSS","SSSSSSSS","CSSSSS?S"])
        self.assertEqual(r["groups"]["x"][2],"SSSSSSSC")
