from itertools import product
import unittest

from . import outcome_witness as w


class OutcomeWitnessTests(unittest.TestCase):
    def test_saturated_weights_and_gate(self):
        state = w.EMPTY
        for step in range(6):
            state = w.update(state, 1)
            self.assertEqual(state[:4], tuple(int(step>=i) for i in range(4)))
        # A first observation of a second feature stays silent under the gate.
        state = w.update(state, 2)
        self.assertEqual(state, (3,1,1,0,1))
        state = w.update(state, 2)
        self.assertEqual(state, (3,3,0,0,3))
        for _ in range(4):
            state = w.update(state, 0)
        self.assertEqual(state, w.EMPTY)

    def test_every_prefix_matches_both_references(self):
        images = {0:[], 1:[0], 2:[1023], 3:[0,1023]}
        packed = {i:w.pack(value) for i,value in images.items()}
        for seq, state in w.sequences(packed, 3):
            original, _ = w.verify(seq, images, {"Y":1})
            self.assertEqual(original, state)
        self.assertEqual([s for s,_ in w.sequences(packed,3)],list(product(images,repeat=3)))

    def test_firing_requires_eight_and_uses_no_copy(self):
        images = {7:list(range(7)), 8:list(range(8))}
        targets = {key:w.pack(images[n]) for key,n in (("X",7),("Y",8))}
        rows, hits = w.enumerate_pool(images, targets, 1)
        self.assertEqual([r["checked"] for r in rows],[1,2])
        self.assertEqual([r["both"] for r in rows],[0,1])
        self.assertEqual(hits,[dict(indices=(8,), drive=[8,8], x=[-9,-9], own=[[8],[8]])])

    def test_invalid_images(self):
        for fields in ([-1],[1024],[3,3]):
            with self.assertRaises(ValueError):
                w.pack(fields)
