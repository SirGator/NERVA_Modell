import unittest
from . import context_cross as cross


class ContextCross(unittest.TestCase):
    def test_substitute_only_one_measured_window(self):
        own,other = [0,1,2],[3,4,5]
        for mode,expected in zip(cross.MODES,([3,4,5],[3,1,2],[0,4,2],[0,1,5]),strict=True):
            self.assertEqual(cross.substitute(own,other,mode),expected)
        self.assertEqual(own,[0,1,2])
        with self.assertRaises(ValueError):
            cross.substitute(own,other[:2],"all")

    def test_unexpected_changes_stay_visible(self):
        self.assertEqual(cross.outcome(None,"x","x"),"follow")
        self.assertEqual(cross.outcome("x",None,None),"follow")
        self.assertEqual(cross.outcome("x",None,"x"),"stay")
        self.assertEqual(cross.outcome("x","x","x"),"same")
        self.assertEqual(cross.outcome("x","x",None),"split")
        self.assertEqual(cross.outcome("x",None,"w"),"third")

    def test_only_the_unobserved_consequence_can_differ(self):
        seq = [dict(episode=0,task=20,slot=i,role="observe" if i<2 else "own",
                    cue=["x"],image=str(i),sensor=str(i),external=[],sent=[],executed=[])
               for i in range(3)]
        other = [r.copy() for r in seq]
        other[2]["sent"] = ["x"]
        cross.align(seq,other)
        for k,bad in (("slot",0),("sensor","bad"),("image","bad"),("sent",["x"]),
                      ("executed",["x"]),("task",21),("cue",["w"])):
            with self.subTest(field=k), self.assertRaises(ValueError):
                cross.align(seq,[other[0],dict(other[1],**{k:bad}),other[2]])
