"""Interventions and scoring for H217."""
import unittest
from unittest.mock import patch

import numpy as np

from . import anticipation_study as lab, anticipation_audit as audit
from .anticipate import Anticipation


class TestAnticipationStudy(unittest.TestCase):
    def setUp(self):
        self.net = Anticipation()
        self.inputs = [(0,i) for i in range(10)]
        for _ in range(2):
            self.net.learn(self.inputs[:1],[3])
            self.net.learn(self.inputs[1:],[])

    def test_tolerance_is_inclusive_and_needs_excitation(self):
        for size in (1,9,10):
            for arm in lab.TEST:
                p = lab.predict(self.net,self.inputs[:size],arm,[2])
                expect = size<=(9 if arm=="tolerant" else 1)
                self.assertEqual(p["fired"],[3] if expect else [])
                self.assertEqual(p["relay"],[2,3] if expect and arm!="silent" else [2])
        for empty in ([],self.inputs[1:3],[(0,10)]):
            self.assertEqual(lab.predict(self.net,empty,"tolerant",[])["fired"],[])

    def test_single_relay_on_coincident_spikes(self):
        x = self.inputs[:1]
        on = np.zeros((29,1024),bool)
        learned = dict(afferents=10,contacts=1,confirmed=1)
        p = dict(lab.predict(self.net,x,"exact",[3]),optical=[],changes=[0]*4,**learned)
        self.assertEqual(p["relay"],[3])
        bins = [dict(relay=[int(1<=j<=8 and i==3) for i in range(29)]) for j in range(32)]
        net = dict(prediction=p,bins=bins,local=dict(fired=[3],active=[]))
        audit.check_prediction(net,x,"exact",self.net,on,learned)
        for t in (0,1,8,9):
            bins[t]["relay"][3]+=1
            with self.assertRaises(ValueError):
                audit.check_prediction(net,x,"exact",self.net,on,learned)
            bins[t]["relay"][3]-=1

    def score(self,keys,visible=True):
        rows = [dict(task=8,trial=0,episode=0,i=i,role="own",after=i,sent=[] if key is None else [key])
                for i,key in enumerate(keys+[None]*(8-len(keys)))]
        with patch.object(audit.k,"terminal_line",return_value="line" if visible else "bad"):
            return audit.outcome(rows,None,[{"line"},set()])

    def test_first_free_and_first_executed(self):
        s = self.score([None,"l","s","ret"])
        self.assertTrue(s["first"] and s["primary"] and s["intermediate"])
        self.assertFalse(s["first_free"])

    def test_later_tap_or_stale_output_does_not_count(self):
        s = self.score(["l","s","ret","ret"])
        self.assertTrue(s["intermediate"])
        self.assertFalse(s["primary"])
        for bad in (self.score(["ret","l","s","ret"]),self.score(["l","s","ret"],False)):
            self.assertFalse(bad["primary"] or bad["intermediate"])

    def test_complete_plan(self):
        plan = list(lab.schedule())
        self.assertEqual([j for _,_,j,_ in plan],list(range(24)))
        for condition in ("silent","exact","tolerant"):
            self.assertEqual([(i,x) for arm,i,j,x in plan if arm==condition],
                             list(enumerate((8,9,12,13,14,15,16,17))))


if __name__=="__main__":
    unittest.main()
