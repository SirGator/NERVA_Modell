"""Numerical checks for the passive change channel comparison."""
from unittest import TestCase

import numpy as np

from .binding_cap import DIVISORS, patterns, predict, variants


class CapTest(TestCase):
    def test_scaling_matches_binary32_and_preserves_distinctions(self):
        a = np.linspace(0, .2, 4096, dtype=np.float32)
        b = a[::-1]
        v = variants(a, b)
        self.assertEqual(v[1].shape, (8192,))
        for k in DIVISORS:
            self.assertTrue(np.all(v[k] <= 120))
            self.assertTrue(np.all(v[k] >= 0))
            np.testing.assert_array_equal(v[k][:4096], v[k][4096:][::-1])
            self.assertFalse(np.any(v[k][:4096]*v[k][4096:]))
            if k > 1:
                np.testing.assert_array_equal(v[k//2], np.minimum(2*v[k], 120))

    def test_distinct_labels_in_one_class(self):
        x, y = np.array([4.]), np.array([8.])
        v = patterns([(dict(key=k, id=i), z) for i, (k, z) in enumerate(zip("llpq", [x, x, x, y]))])
        self.assertEqual((v["unique"], v["ambiguous"], v["unavoidable"]), (2, 3, 1))

    def test_fewer_collisions_can_hurt_an_individual_query(self):
        def match(div):
            def event(label, raw, own):
                return dict(key=label, id=label, arm="shift" if own else "aligned", own=own), \
                    np.array([min(raw/div, 120.)])
            return predict([event("l", 200, True), event("p", 110, True)], [event("l", 120, False)])[0]["labels"]
        self.assertEqual((match(1), match(2)), (["l"], ["p"]))
