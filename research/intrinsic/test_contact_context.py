"""H259. Compare the margin shortcut to explicit dilation and exhaustive translations."""
import unittest
import numpy as np
from . import contact_context as c


class Context(unittest.TestCase):
    def test_sides_must_share_a_placement(self):
        # The middle dark point occurs twice. One place supports left, the other right.
        frame=np.array([[0,1,1,1,0]],bool)
        template=np.array([[[1,0,1,0,1]]],bool)
        hits,b=c.widths(frame,template,np.array([0]),np.array([2]),[np.array([0])],1,1)
        self.assertEqual(hits,[dict(unit=0,offsets=[[-1,0,1]])])
        self.assertEqual(b,dict(left=[1],right=[1],both=[0]))

    def test_no_context_cannot_create_a_missing_template(self):
        actual=np.zeros((1,5),bool)
        full=np.ones((1,1,5),bool)
        hits,b=c.widths(actual,full,np.array([0]),np.array([2]),[np.array([0])],3,2)
        self.assertEqual(hits,[])
        self.assertEqual(c.response(b["both"],[["x"]],0),[])

    def test_conflict_is_never_broken_by_output_order(self):
        self.assertEqual(c.response([1,0,-1],[["quiet"],["x"],["y"]],0),["quiet","x"])
        self.assertEqual(c.response([1,0,-1],[["quiet"],["x"],["y"]],1),["quiet"])
        self.assertEqual(c.response([1,0,-1],[["quiet"],["x"],["y"]],2),[])

    def test_all_offsets_against_explicit_dilation(self):
        rng=np.random.default_rng(71)
        for _ in range(12):
            frame=rng.integers(0,2,(3,9),dtype=bool)
            full=rng.integers(0,2,(4,3,9),dtype=bool)
            full[0]=frame
            y,x=np.divmod(rng.choice(frame.size,5,replace=False),9)
            groups=[np.arange(2),np.arange(2,5)]
            _,bounds=c.widths(frame,full,y,x,groups,radius=3,maximum=4)
            for w in range(5):
                for key in c.DIRECTIONS:
                    offsets=range(0 if key=="right" else -w,1 if key=="left" else w+1)
                    regions=[{(y[i],x[i]+k) for i in g for k in offsets if 0<=x[i]+k<9}
                             for g in groups]
                    for n,t in enumerate(full):
                        match=all(any(all(0<=b+d<9 and t[a,b]==frame[a,b+d] for a,b in g)
                                      for d in range(-3,4)) for g in regions)
                        self.assertEqual(match,bounds[key][n]>=w)
