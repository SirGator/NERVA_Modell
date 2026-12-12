import unittest

import numpy as np
from . import order_study as lab, order_desk as desk, order_probe, ordered_fields


class Presentation(unittest.TestCase):
    def test_schedule(self):
        phases = list(lab.schedule("train"))
        self.assertEqual(len(phases),3)
        for arm,_,rows in phases:
            self.assertEqual(len(rows),16)
            self.assertEqual([x[0]for x in rows],[20,21,21,20]*4)
            self.assertEqual([x[1]for x in rows],[[c] for c in "bnkq" for _ in range(4)])
            self.assertEqual([int(x[2]) for x in rows],
                             {"matched":[1,0,0,1],"crossed":[0,1,1,0],"mixed":[1,1,0,0]}[arm]*4)
        checks = list(lab.schedule("tests"))
        self.assertEqual(len(checks),60)
        for arm in lab.ARMS:
            series = [(part,rows[0]) for a,part,rows in checks if a==arm]
            self.assertEqual(series,list(enumerate((t,[c],False) for i in range(20,30,2)
                                                   for c in "wx" for t in (i,i+1))))

    def test_visible_controls(self):
        for i in range(20,30,2):
            left,right = desk.TASKS[i:i+2]
            self.assertEqual(len(left),len(right))
            self.assertEqual(sorted(left.rstrip(".").split()),sorted(right.rstrip(".").split()))
            self.assertEqual(desk.settings(i),desk.settings(i+1))
        self.assertEqual([desk.settings(i) for i in range(20,30,2)],
                         [(0,0),(9,0),(0,6),(0,0),(0,0)])
        self.assertEqual(len({desk.name(i) for i in range(30)}),30)

    def test_roles(self):
        for again in (False,True):
            self.assertEqual([lab.teacher(["w"],again,j) for j in range(6)],
                             [["w"],["backspace"]]+([["w"],["backspace"]] if again else [[],[]])+[[],[]])

    def test_score_first_choice(self):
        series = [{"cue":cue[0],"task":task,"keys":[None,None,k]}
                  for (task,cue,_),k in zip(lab.tests(),["w",None,None,"x"]*5,strict=True)]
        self.assertEqual(order_probe.score(series),[[1,1]]*5)


class LeanWitnesses(unittest.TestCase):
    def test_near(self):
        a,b = (np.full((2,16),153,dtype=np.int16) for _ in range(2))
        a[0,5] = a[1,10] = b[0,10] = b[1,5] = 0
        x,y = (ordered_fields.encode(ordered_fields.counts(v))for v in (a,b))
        self.assertEqual([x[24],y[24],x[66],y[66]],[4,0,0,4])

    def test_far(self):
        a,b = (np.full((800,1280),153,dtype=np.int16) for _ in range(2))
        a[0,98] = a[1,196] = b[0,196] = b[1,98] = 0
        x,y = map(ordered_fields.counts,(a,b))
        self.assertEqual(x.sum(),15776640)
        np.testing.assert_array_equal(x,y)
