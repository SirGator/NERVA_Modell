"""Small exhaustive controls for context estimated solely from prior placements."""
from itertools import product
from unittest import TestCase

import numpy as np
from . import local_margins as m


class Margins(TestCase):
    def test_all_placements_not_best_pair(self):
        hit=[[(16,2),(2,16)],[(9,6)],[(2,3)],[(7,8)]]
        again=[[(8,6)],[(5,7)],[(9,2)],[(11,3)]]
        limits,counts=m.preserve([[hit],[],[hit,again]])
        self.assertEqual(limits,((2,2),(5,6),(2,2),(7,3)))
        self.assertEqual(counts,[5,3,3,3])
        self.assertEqual(m.preserve([[],[]]),(m.BASE,[0]*4))
        with self.assertRaises(ValueError):
            m.preserve([[[[],[],[],[]]]])
        with self.assertRaises(ValueError):
            m.preserve([[[[(1,16)]]*4]])

    def test_all_smaller_and_no_larger_pair_preserves_matches(self):
        for a,b,c,d in product(range(2,6),repeat=4):
            observed=[(a,b),(c,d)]
            hit=[observed]*4
            margins,_=m.preserve([[hit]])
            for left,right in product(range(2,7),repeat=2):
                valid=all(left<=x and right<=y for x,y in observed)
                self.assertEqual(valid,left<=margins[0][0] and right<=margins[0][1])
            for widths in m.variants(margins).values():
                self.assertTrue(all(2<=p<=min(a,c) and 2<=q<=min(b,d) for p,q in widths))

    def test_edges_against_direct_horizontal_match(self):
        fields=object.__new__(m.Fields)
        fields.arrays={}
        fields.y=np.arange(4)
        fields.x=np.array([0,5,1210,1279])
        fields.groups=[np.array([j]) for j in range(4)]
        rng=np.random.default_rng(16)
        fields.full=rng.integers(2,size=(1,4,1280),dtype=np.int8).astype(bool)
        widths=((2,6),(3,2),(2,5),(6,2))
        expected=[]
        for i,(l,r) in enumerate(widths):
            x=fields.x[i]
            sites=range(max(0,x-l),min(1280,x+r+1))
            expected.append([d for d in range(-64,65) if all(0<=p+d<1280 and
                             fields.full[0,i,p]==fields.full[0,i,p+d] for p in sites)])
        self.assertEqual(fields.read(fields.full[0],widths),[dict(unit=0,offsets=expected)])
