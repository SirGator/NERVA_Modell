"""Control cases for optical succession and the additional inhibitory input."""
import unittest
from .successor_audit import successor,evidence
from .optical_successor import QUIET


class SuccessorTests(unittest.TestCase):
    def test_multiple_sources_and_a_provisional_edge(self):
        weights = {(0,1):1,(0,2):2,(1,2):2,(1,4):2,(0,QUIET):2}
        self.assertEqual(successor(weights,[0,1],False,True,True),
                         dict(fired=[2,4],quiet=True,held=False,changes=0,confirmed=4))
        self.assertEqual(successor(weights,[],False,False,False)["fired"],[])

    def test_new_unknown_image_interrupts_quiet(self):
        for changed,copied in ((False,False),(False,True),(True,False),(True,True)):
            r = successor({},[],True,changed,copied)
            self.assertFalse(r["quiet"])
            self.assertEqual(r["held"],not (changed or copied))

    def test_overlap_is_not_an_additional_current(self):
        def step(i,image):
            return dict(stage="second",i=i,net=dict(
                local=dict(fired=[4]),prediction=dict(fired=[6]),
                successor=dict(quiet=True,held=False,fired=[2,4,6]),
                quiet=dict(connected=True,fired=[image,False])))
        a,b = evidence([step(0,True),step(1,False)])
        self.assertFalse(a["additional"])
        self.assertTrue(b["additional"])
        self.assertEqual(a["concurrent"],[4,6])
        self.assertEqual(a["new"],[2])
