"""Small counterexamples for the H272 and H273 retinal bridge."""
import unittest
import numpy as np
from . import retinal_bridge as b, bridge_check as check


class ContactTests(unittest.TestCase):
    def test_confirmations(self):
        # Even two matching units of one kind in a single frame count just once.
        ids=np.array([0,0,1])
        fired=np.array([[1,1,1,0],[1,1,0,0],[1,0,1,1],[1,0,0,1]],np.uint8)
        hits=[[0,1],[1],[2],[2]]
        self.assertEqual(b.contacts(ids,fired,hits),[[1],[3]])
        self.assertEqual(b.contacts(ids,fired,[[],[],[],[]]),[[],[]])

    def test_conflict_after_saturation(self):
        fired=np.ones((262,1),np.uint8)
        ids=np.array([0,1])
        self.assertEqual(b.contacts(ids,fired,[[0]]*261+[[1]]),[[0],[]])
        self.assertEqual(b.contacts(ids,fired,[[0]]*260+[[1]]*2),[[],[]])


class CompletionTests(unittest.TestCase):
    def read(self,a,bits,competitive,places=None):
        data=np.array([1]*a+[0]*(4-a)+[1]*bits+[0]*(4-bits),np.uint8)
        return check.activate([[0,1]],[[[0,1,2,3],[4,5,6,7]]],data,
                              [places if places is not None else [[],[]]],competitive)

    def test_all_counts(self):
        for a in range(5):
            for other in range(5):
                for competitive in (False,True):
                    groups,units=self.read(a,other,competitive)
                    rival=1 if competitive else 2
                    winner=0 if a>=3 and other<=rival else 1 if other>=3 and a<=rival else None
                    self.assertEqual(groups[0]["winner"],winner)
                    self.assertEqual(units,[] if winner is None else [dict(unit=winner,offsets=[[]])])

    def test_competing_literal(self):
        for mode in (False,True):
            act,hits=self.read(4,0,mode,[[],[-4,3]])
            self.assertIsNone(act[0]["winner"])
            self.assertEqual(hits,[dict(unit=1,offsets=[[-4,3]])])

    def test_multiple_holes(self):
        for mode in (False,True):
            act,hits=check.activate([[0],[0]],[[[0]],[[0]]],np.ones(1,np.uint8),[[[]],[[]]],mode)
            self.assertEqual([g["winner"] for g in act],[0,0])
            self.assertFalse(hits)

    def test_empty_bank(self):
        for mode in (False,True):
            act,hits=check.activate([[0]],[[[]]],np.zeros(1,np.uint8),[[[]]],mode)
            self.assertIsNone(act[0]["winner"])
            self.assertFalse(hits)

    def test_weakening_can_release_a_rival(self):
        self.assertFalse(self.read(2,4,True)[1])
        self.assertEqual(self.read(1,4,True)[1][0]["unit"],1)

    def test_h272_observations(self):
        for a,c,expected in [(10,53,None),(19,7,0),(2,55,1)]:
            data=np.r_[np.arange(19)<a,np.arange(55)<c].astype(np.uint8)
            act,_=check.activate([[0,1]],[[list(range(19)),list(range(19,74))]],data,[[[],[]]],True)
            self.assertEqual(act[0]["winner"],expected)
