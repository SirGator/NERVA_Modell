import unittest
import numpy as np
from .anticipate import Anticipation, features, lesson
from .local_pattern import patterns


class AnticipationTest(unittest.TestCase):
    def test_exact_coordinates_and_pooling(self):
        image=np.random.default_rng(42).integers(0,154,(16,24),dtype=np.int16)
        def value(y,x):
            return sum(1<<(8*dy+dx) for dy in range(8) for dx in range(8)
                       if image[y+dy,x+dx]<=71)
        self.assertEqual(features(image,"fixed"),
                         [(y*3+x,value(8*y,8*x)) for y in range(2) for x in range(3)])
        self.assertEqual(features(image,"pooled"),
                         sorted({(0,value(y,x)) for y in range(9) for x in range(17)}))
        self.assertEqual(features(np.full((8,8),71),"pooled"),[(0,2**64-1)])

    def test_familiarity_and_conflicting_contacts(self):
        a,b,c = (0,1),(0,2),(0,3)
        layer = Anticipation()
        self.assertEqual(layer.learn([a,b],[0,2]),[2,0,4,0])
        self.assertEqual(layer.discharge([a])["fired"],[])
        self.assertEqual(layer.learn([a,b],[0,2]),[2,2,4,4])
        self.assertEqual(layer.learn([a,b],[0,2]),[0,0,0,0])
        self.assertEqual(layer.discharge([a,c])["fired"],[0,2])
        for _ in range(2):
            layer.learn([c],[2,4])
        self.assertEqual(layer.discharge([a,c])["fired"],[2])
        self.assertEqual(layer.discharge([c])["fired"],[2,4])
        layer.learn([c],[0])
        self.assertEqual(layer.discharge([a,c])["fired"],[2])
        layer.learn([c],[0])
        self.assertEqual(layer.discharge([a,c])["fired"],[0,2])

    def test_delay_precedes_readout_and_empty_first_step(self):
        x=np.zeros((8,8),np.int16)
        y=x.copy()
        y[4,4]=100
        mask=np.zeros((29,1024),bool)
        mask[0,patterns(x,y)]=True
        a,b = [dict(gray=g,pooled=features(g,"pooled")) for g in (x,y)]
        for lag,target in [(1,a),(0,b)]:
            model,trace = lesson(mask,[a,b,a,b],"pooled","dual",lag)
            self.assertEqual(trace[0]["fired"],[])
            self.assertEqual(model.discharge(target["pooled"])["fired"],[0])
            self.assertEqual(model.discharge((b if lag else a)["pooled"])["fired"],[])


if __name__=="__main__":
    unittest.main()
