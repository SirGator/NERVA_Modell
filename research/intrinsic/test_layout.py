import unittest
import numpy as np
from . import layout_study as lab, pattern_probe as probe


class Layout(unittest.TestCase):
    def test_schedule(self):
        tests = list(lab.schedule())
        self.assertEqual(len(tests),48)
        self.assertEqual([r[2] for r in tests],list(range(48)))
        for trial in range(0,48,2):
            a,b = tests[trial:trial+2]
            self.assertEqual(a[0],b[0])
            self.assertEqual(a[-1],b[-1])
            self.assertEqual(a[3]+1,b[3])
        for a in range(0,48,12):
            self.assertEqual([(t,c) for *_,t,c in tests[a:a+12]],
                             [(t,[c]) for base in (14,16,18) for c in "wx" for t in (base,base+1)])

    def test_gui_control(self):
        for arm,z,n in (("base",0,0),("right",0,9),("small",6,0),("both",6,11)):
            self.assertEqual([v for v,_ in lab.controls(arm)],
                             [["alt","tab"]]+[["ctrl","minus"]]*z+[["ctrl","home"]]+[["spc"]]*n+
                             [["ctrl","s"],["alt","tab"]])

    def test_encoding(self):
        h = np.zeros(512,dtype=np.int64)
        h[:9] = [0,1,2,63,255,256,1024,4064,4096]
        h[-1] = 1024000-h.sum()
        for mode,head in (("count",[0,1,2,63,255,255,255,255,255]),
                          ("root",[0,4,5,31,63,64,128,254,255])):
            result = probe.encode(h,mode)
            self.assertEqual(result[:9].tolist(),head)
            self.assertEqual(result[511],255)
            self.assertFalse(result[512:].any())

    def test_current(self):
        rng = np.random.default_rng(42)
        x = rng.integers(0,256,(9,4096),dtype=np.int64)
        z = rng.integers(0,1025,(9,29),dtype=np.int64)
        reader = probe.Reader(x,z)
        weights = 9*z.T@x-np.outer(z.sum(0),x.sum(0))
        self.assertEqual(reader.current(x[-1]),(weights@(9*x[-1]-x.sum(0))).tolist())

    def test_constant_columns(self):
        reader = probe.Reader(np.full((4,4096),193,dtype=np.int64),
                              np.arange(4*29,dtype=np.int64).reshape(4,29))
        self.assertEqual(reader.current(np.arange(4096,dtype=np.int64)%256),[0]*29)

    def test_pair_direction_and_shifts(self):
        rows = [dict(keys=[None,None,None],single=[None,None,None],cue=t[-1][0],layout=t[0])
                for t in lab.schedule()]
        rows[0]["keys"][2] = rows[0]["cue"]
        rows[13]["keys"][2] = rows[13]["cue"]
        rows[24]["single"][2] = rows[24]["cue"]
        rows[36]["single"][2] = rows[36]["cue"]
        result = probe.summarize(rows)
        self.assertEqual(result["flips"],[2,0])
        self.assertEqual([sum(v["joint"]) for v in result["scores"]],[1,0,0,0])
        self.assertEqual([sum(v["reverse"]) for v in result["scores"]],[0,1,0,0])
        single = probe.summarize(rows,"single")
        self.assertEqual(single["flips"],[0,0])
        self.assertEqual([sum(v["joint"]) for v in single["scores"]],[0,0,1,1])
