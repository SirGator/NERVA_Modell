"""EFR3. Synthetic checks of the passive comparison and intervention accounting."""
import unittest
import numpy as np
from . import retinal_completion as c


def proposal(first,second,fields=None):
    patterns=[[0,1],[0,0]]
    bank=[[[0,1,2,3],[4,5,6,7]],[[8]]]
    bits=np.zeros(9,np.uint8)
    bits[:first]=1
    bits[4:4+second]=1
    places=fields if fields is not None else [[[],[]],[[0],[0]]]
    exact=[j for j,parts in enumerate(zip(*places)) if all(parts)]
    return c.read(patterns,bank,bits,places,[["x"],["y"]],exact)


class CompletionTest(unittest.TestCase):
    def test_confirmations_and_competing_contacts(self):
        values=np.array([[1,1,0],[1,1,0],[1,0,1],[1,0,1]],np.uint8)
        self.assertEqual(c.links([[0,1]],values,[[0],[0],[1],[1]]),[[[1],[2]]])
        self.assertEqual(c.links([[0,1]],values[:1],[[0]]),[[[],[]]])

    def test_inclusive_competition(self):
        self.assertEqual(proposal(3,1)["extra"],["x"])
        self.assertEqual(proposal(4,2)["extra"],[])
        self.assertEqual(proposal(2,0)["extra"],[])
        self.assertEqual(proposal(3,3)["extra"],[])
        self.assertEqual(proposal(0,4)["added"],[1])

    def test_literal_priority_and_two_holes(self):
        self.assertEqual(proposal(4,0,[[[],[0]],[[0],[0]]])["keys"],["y"])
        no_hit=proposal(4,0,[[[],[]],[[],[]]])
        self.assertEqual(no_hit["winners"],[0,None])
        self.assertEqual(no_hit["keys"],[])

    def test_direct_and_replicated_votes(self):
        patterns=[[0,1],[0,0]]
        v=np.array([[1,1,0],[1,1,0],[0,1,1],[0,1,1]],np.uint8)
        answers=[]
        for copies in (1,4,16):
            bits=np.repeat(v,copies,axis=1)
            bank=c.links(patterns,bits,[[0],[0],[1],[1]])
            out=c.read(patterns,bank,bits[0],[[[],[]],[[1],[1]]],[["x"],["y"]],[])
            answers.append(out["keys"])
        self.assertEqual(answers,[["x"]]*3)

    def test_failures_and_quiet_are_distinct(self):
        self.assertEqual(c.assess([],"x"),"absent")
        self.assertEqual(c.assess(["quiet"],"x"),"quiet")
        self.assertEqual(c.assess(["y"],"x"),"wrong")
        self.assertEqual(c.assess(["x","quiet"],"x"),"multiple")

    def test_previews_and_active_first_question(self):
        events=[dict(keys=[],added=[],winners=[None]) for _ in range(272)]
        for tick in (0,4,8,9,10,26):
            events[tick]=dict(keys=["x"],added=[1],winners=[0])
        events[17]=dict(keys=["quiet"],added=[2],winners=[0])
        result=c.summarize(events,["x"]*16)
        self.assertEqual(result["early_total"],3)
        self.assertEqual(result["early_trials"],1)
        self.assertEqual(result["trials"][0]["first"],0)
        self.assertEqual(result["trials"][0]["later_keys"],1)
        self.assertEqual(result["trials"][1]["early_quiet"],[0])
        self.assertEqual(result["blocks"][0]["correct"],2)
        self.assertEqual(result["blocks"][0]["clean"],1)


if __name__=="__main__":
    unittest.main()
