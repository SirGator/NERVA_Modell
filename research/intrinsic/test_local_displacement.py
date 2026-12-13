"""Small cases for H253, including the Lean row swap and a scalar reference."""
import unittest
import numpy as np
from . import local_displacement as lab


class Displacement(unittest.TestCase):
    def test_row_swap(self):
        image=np.array([[0,1,1,0]],bool)
        templates=np.vstack((image,~image))
        y,x=np.zeros(4,int),np.arange(4)
        together=lab.limits(image,templates,y,x,[x],4)
        local=lab.limits(image,templates,y,x,[x[:2],x[2:]],4)
        self.assertEqual(together.tolist(),[0,5])
        self.assertEqual(local.tolist(),[0,2])
        self.assertEqual(lab.candidates(local,[["x"],["y"]],1),([0],{"x"}))
        self.assertEqual(lab.candidates(local,[["x"],["y"]],2),([0,1],{"x","y"}))

    def test_separate_alignment(self):
        image=np.array([[0,0,1],[1,0,0]],bool)
        templates=np.ones((1,2),bool)
        y,x=np.array([0,1]),np.array([0,0])
        self.assertEqual(lab.limits(image,templates,y,x,[np.arange(2)],2).item(),3)
        self.assertEqual(lab.limits(image,templates,y,x,[np.array([0]),np.array([1])],2).item(),2)

    def test_no_wrap(self):
        frame=np.array([[0,0,1],[0,0,0]],bool)
        for y,x in ((0,0),(1,0)):
            cost=lab.limits(frame,np.ones((1,1),bool),np.array([y]),np.array([x]),[np.array([0])],1)
            self.assertEqual(cost.item(),2)

    def test_split_revisits_rows(self):
        y,x=np.array([1,0,2]),np.array([4,1,1])
        self.assertEqual([i.tolist() for i in lab.partition(y,x,1)],[[1],[2],[0]])
        self.assertEqual([i.tolist() for i in lab.partition(y,x,2)],[[1,2],[0]])
        self.assertEqual([i.tolist() for i in lab.partition(y,x,3)],[[0,1,2]])

    def test_output_is_not_a_template_index(self):
        hits,values=lab.candidates(np.array([1,1,2]),[["x"],["x"],["quiet"]],1)
        self.assertEqual((hits,lab.classify(values,"x")),([0,1],"only_expected"))
        self.assertEqual(lab.classify({"x","quiet"},"x"),"competing")
        self.assertEqual(lab.classify({"quiet"},None),"other")
        self.assertEqual(lab.classify(set(),"quiet"),"absent")

    def test_against_scalar_offsets(self):
        rng=np.random.default_rng(71)
        for _ in range(20):
            image=rng.integers(0,2,(4,9),dtype=bool)
            y,x=np.divmod(rng.choice(image.size,13,replace=False),image.shape[1])
            templates=rng.integers(0,2,(7,len(y)),dtype=bool)
            templates[0]=image[y,x]
            for gap in (None,1,2):
                groups=lab.partition(y,x,gap)
                self.assertEqual(sorted(np.concatenate(groups)),list(range(13)))
                def cost(t,ids):
                    return min((abs(d) for d in range(-4,5) if all(0<=x[i]+d<9 and
                                image[y[i],x[i]+d]==t[i] for i in ids)),default=5)
                reference=[max(cost(t,g) for g in groups) for t in templates]
                self.assertEqual(lab.limits(image,templates,y,x,groups,4).tolist(),reference)
