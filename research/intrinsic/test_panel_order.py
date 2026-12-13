"""Finite course checks, affine coordinates and the sign bound at the vertices."""
from collections import Counter
from itertools import product
import unittest

import numpy as np
from . import panel_cone as cone, panel_order as order, panel_runs as runs


class Orders(unittest.TestCase):
    def test_histories(self):
        for size,table in order.orders(12):
            counts = {runs.direct_counts(word):count for count,word in table.values()}
            self.assertEqual(len(counts),len(table))
            self.assertEqual(counts,dict(runs.classes(size)))
            self.assertEqual(counts,Counter(runs.direct_counts(w) for w in product("AB",repeat=size)))
            for group in order.grouped(table):
                for coeff,count,word in group:
                    direct = runs.direct_counts(word)
                    self.assertEqual(tuple(direct[runs.NAMES.index(n)] for n in order.NAMES),coeff)
                    self.assertEqual(counts[direct],count)

    def test_full_multiplicities(self):
        total = classes = 0
        for size,table in order.orders(64):
            classes += len(table)
            total += sum(x[0] for x in table.values())
        self.assertEqual(classes,87488)
        self.assertEqual(total,2**65-2)

    def test_direct_signed_current(self):
        rng = np.random.default_rng(180)
        x,z,xz = rng.integers(30,size=(7,16)),rng.integers(72,size=(7,2)),rng.integers(200,size=(7,2,16))
        w = np.array([[1,0,1,1,2,3,2],[1,1,0,3,0,2,3]])
        q = rng.integers(11,size=(12,16))
        with self.assertRaises(ValueError):
            order.currents((x,z,xz),w,q,5)
        x[1:] = x[1]
        a = order.currents((x,z,xz),w,q,5)
        for i,row in enumerate(w):
            p = (row @ xz.reshape(7,32)).reshape(2,16)
            d = 5*p-np.outer(row@z,row@x)
            self.assertTrue(np.array_equal(a[i],d@np.sign(5*q-row@x).T))

    def test_coordinates(self):
        # Exact weights with denominator L² for triangle times height.
        rng = np.random.default_rng(181)
        for n in (65,66,100,173,1001):
            for word in ("A"*n,"B"*n,("AB"*n)[:n],("BA"*n)[:n],"".join(rng.choice(list("AB"),n))):
                a = word.count("A")
                r = word.count("AB")
                u = min(a,n-a)
                v = np.array(list(cone.corners(word[0],word[-1],int(a>n-a))))
                weights = np.outer([n-65,65],[n-2*u,2*r,2*(u-r)]).ravel()
                self.assertEqual(int(weights.sum()),n*n)
                self.assertTrue(np.all(weights >= 0))
                direct = runs.direct_counts(word)
                counts = np.array([1]+[direct[runs.NAMES.index(x)] for x in order.NAMES])
                self.assertTrue(np.array_equal(weights@v,130*n*counts))

    def test_uncertain_and_zero(self):
        n = np.ones(6,dtype=np.int64)
        x = np.zeros((6,4096),dtype=np.int64)
        p = x.copy()
        p[:,:4] = [3,5,7,11]
        x[:,1] = 2
        x[0,2] = 2
        q = np.zeros((12,4096),dtype=np.int64)
        q[:,:3] = 1
        bounds = cone.certificate(n,x,0*n,p,q)
        self.assertEqual(bounds[0]["uncertain"],1)
        self.assertEqual(bounds[0]["upper"],[2*(3-5+7)]*21)
        with self.assertRaises(ValueError):
            cone.certificate(n,x,0*n,p,q+255)
