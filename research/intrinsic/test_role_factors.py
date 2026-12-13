import unittest

import numpy as np

from . import role_factors as f


def cube():
    images,labels,outputs = [],[],[]
    for q,a,b in f.KEYS:
        e = f.expected((q,a,b))
        for glyph in ("-",e):
            labels.append((q,a,b,glyph))
            images.append([q==38,a=="x",b=="y",glyph!="-",glyph=="x",glyph=="y"])
            outputs.append(["quiet" if glyph!="-" else e])
    return np.array(images),labels,outputs


class RoleFactors(unittest.TestCase):
    def test_partition(self):
        x,labels,_ = cube()
        extra = np.column_stack((x,x[:,0]^x[:,1],np.zeros(len(x),bool)))
        masks = f.source_groups(extra,labels)
        self.assertEqual({i:np.flatnonzero(g).tolist() for i,g in masks.items()},
                         dict(Q=[0],A=[1],B=[2],R=[3,4,5],constant=[7],ambiguous=[],mixed=[6],
                              occupied=[3],only_x=[4],only_y=[5]))
        question = f.partition(x[::2],f.KEYS,f.AXES)
        self.assertEqual(np.flatnonzero(question["constant"]).tolist(),[3,4,5])

    def test_confound(self):
        x = np.array([[True,False],[False,False]])
        parts = f.partition(x,[(0,0),(1,1)],["a","b"])
        self.assertTrue(parts["ambiguous"][0])
        self.assertFalse(parts["a"].any() or parts["b"].any())
        self.assertEqual(f.location(np.array([3,5]),4),dict(count=2,box=[1,0,4,2]))
        with self.assertRaises(ValueError):
            f.partition(x,[(0,1)],["a","b"])

    def test_omissions(self):
        x,labels,outputs = cube()
        masks = f.source_groups(x,labels)
        questions = dict(zip(f.KEYS,x[::2],strict=True))
        controls = f.control(x,outputs,masks,questions)
        self.assertEqual(controls["intact"]["unique"],8)
        for key in ("Q","A","B"):
            self.assertEqual(controls[key]["competing"],4)
            self.assertEqual(controls[key]["unique"],4)
        self.assertEqual(controls["AB"]["competing"],8)
        self.assertEqual(controls["R"]["simultaneous"],8)
        self.assertEqual(controls["QABR"]["absent"],8)
        self.assertEqual(len(controls),16)

    def test_adjacency(self):
        x,labels,outputs = cube()
        extended = np.column_stack((x,x[:,0]))
        edges = f.adjacent(x,outputs,f.source_groups(x,labels),
                           dict(zip(f.KEYS,extended[::2],strict=True)),np.arange(7)<6)
        self.assertEqual(len(edges),12)
        for e in edges:
            self.assertTrue(e["same_axis"])
            self.assertEqual(e["selected"],1)
            self.assertEqual(e["outside"],int(e["axis"]=="Q"))
            self.assertEqual(e["different_goal"],len(e["comparison"]["fired"])==2)
            self.assertEqual(f.neighbor(e["right"],e["axis"]),e["left"])
        self.assertEqual(sum(e["different_goal"] for e in edges),6)

    def test_fixed_mask_and_record(self):
        x,_,outputs = cube()
        model = dict(full=np.column_stack((x,np.zeros(16,bool))),images=x,outputs=outputs,
                     mask=np.arange(7)<6,question_index={k:2*i for i,k in enumerate(f.KEYS)})
        query = model["full"][0].copy()
        query[-1]=True
        binding = dict(learn=False,hits=1,changes=0,varying=6,fired=[f.PORTS.index("x")],quiet=False)
        result = f.match(model,f.KEYS[0],query,binding)
        self.assertEqual((result["full"],result["inside"],result["outside"]),(1,0,1))
        self.assertTrue(result["matches_reference"])
        for field,value in (("hits",0),("quiet",True),("fired",[]),("varying",5),("learn",True),("changes",1)):
            with self.assertRaises(ValueError):
                f.match(model,f.KEYS[0],query,dict(binding,**{field:value}))
