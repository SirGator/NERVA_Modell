"""H176. Synthetic integer checks without recordings, model binaries or a guest."""
import unittest

import numpy as np

from . import panel_memory as panel
from .dendrite import Dendrites, G, K, LIMIT


class PanelMemory(unittest.TestCase):
    def setUp(self):
        self.d = Dendrites()
        self.x = np.zeros(G, dtype=np.int64)
        self.z = np.zeros(K, dtype=np.int64)

    def snapshot(self):
        return (self.d.n, self.d.sx.tobytes(), self.d.sz.tobytes(), self.d.sxz.tobytes())

    def reject(self, label, learn=True):
        old = self.snapshot()
        with self.assertRaisesRegex(ValueError, label):
            panel.advance(self.d, self.x, self.z, learn)
        self.assertEqual(self.snapshot(), old)

    def test_original_through_256_and_frozen_read(self):
        rng = np.random.default_rng(71)
        old = Dendrites()
        self.assertEqual((LIMIT, panel.LIMIT), (256, 288))
        for i in range(257):
            x = rng.integers(0, 256, G, dtype=np.int64)
            z = rng.integers(0, 1025, K, dtype=np.int64)
            self.assertEqual(panel.advance(self.d, x, z, i < 256), old.advance(x, z, i < 256))
        self.assertEqual(self.d.n, old.n)
        for field in ("sx", "sz", "sxz"):
            np.testing.assert_array_equal(getattr(self.d, field), getattr(old, field))
        with self.assertRaises(ValueError):
            old.advance(x, z, True)
        self.assertEqual(panel.advance(self.d, x, z, True)["n"], 256)
        self.assertEqual(self.d.n, 257)

    def test_extreme_opposite_currents_and_last_update(self):
        # Two groups of 144. The first motor is positively correlated with
        # brightness, the second is negatively correlated, all others are silent.
        high, low = self.x+255, self.x
        lit, dark = self.z.copy(), self.z.copy()
        lit[0], dark[1] = 1024, 1024
        for _ in range(144):
            panel.advance(self.d, low, dark, True)
        for _ in range(143):
            panel.advance(self.d, high, lit, True)
        # Independent scalar arithmetic. With a dark and b lit observations,
        # C = a*b*255*1024 and Y(high) = a*255.
        before = 4096 * 144**2 * 143 * 255**2 * 1024
        obs = panel.advance(self.d, high, lit, True)
        self.assertEqual(obs, dict(n=287, excitation=lit.tolist(), current=[before, -before]+[0]*(K-2)))
        self.assertEqual(self.d.n, 288)
        self.assertTrue(np.all(self.d.sx == 144*255))
        self.assertTrue(np.all(self.d.sxz[0] == 144*255*1024))
        self.assertFalse(self.d.sxz[1:].any())
        old = self.snapshot()
        full = 4096 * 144**3 * 255**2 * 1024
        for x, v in ((high, full), (low, -full)):
            obs = panel.advance(self.d, x, dark, False)
            self.assertEqual(obs["current"], [v, -v]+[0]*(K-2))
            self.assertEqual(obs["n"], 288)
        self.assertEqual(self.snapshot(), old)
        self.reject("end of panel assay")

    def test_zero_and_full_constant_states(self):
        self.assertEqual(panel.advance(self.d, self.x, self.z, False)["current"], [0]*K)
        self.d.n = 288
        self.d.sx.fill(288*255)
        self.d.sz.fill(288*1024)
        self.d.sxz.fill(288*255*1024)
        self.assertEqual(panel.advance(self.d, self.x, self.z, False)["current"], [0]*K)

    def test_joint_bounds_before_read_or_write(self):
        self.d.n = 2
        for sx, sz, sxz in [
                (510, 1024, 255*1024-1),  # less than Z*sx + X*sz - n*X*Z
                (1, 1024, 1025),          # greater than Z*sx
                (255, 1, 256),            # greater than X*sz
                (0, 0, -1), (510, 2048, np.iinfo(np.int64).max)]:
            with self.subTest(sx=sx, sz=sz, sxz=sxz):
                self.d.sx[-1], self.d.sz[-1], self.d.sxz[-1, -1] = sx, sz, sxz
                self.reject("panel joint", False)
                self.reject("panel joint")

    def test_bad_checkpoint_is_rejected_before_arithmetic(self):
        for count in (-1, 289, 2**64, 1.0, True):
            self.d.n = count
            self.reject("observation count", False)
        self.d.n = 1
        for a, bound in ((self.d.sx, 255), (self.d.sz, 1024)):
            for bad in (-1, bound+1, np.iinfo(np.int64).max):
                a[-1] = bad
                self.reject("marginals")
            a[-1] = 0
        self.d.sxz = self.d.sxz.astype(np.int32)
        self.reject("joint counts")
        self.d.sxz = np.zeros((G, K), dtype=np.int64)
        self.reject("joint counts")

    def test_input_ranges_and_types(self):
        for a, bound in ((self.x, 255), (self.z, 1024)):
            for bad in (-1, bound+1):
                a[-1] = bad
                self.reject("panel inputs")
            a[-1] = 0
        for x, z in ((self.x[:-1], self.z), (self.x, self.z[:-1]),
                     (self.x.astype(np.int32), self.z), (self.x, self.z.astype(np.float64))):
            with self.assertRaisesRegex(ValueError, "panel inputs"):
                panel.advance(self.d, x, z, False)
        self.assertEqual(self.d.n, 0)

    def test_read_only_storage_rejects_update_without_partial_writes(self):
        self.d.sz.flags.writeable = False
        self.x[0], self.z[0] = 1, 2
        self.reject("read-only")
        self.assertEqual(panel.advance(self.d, self.x, self.z, False)["n"], 0)
