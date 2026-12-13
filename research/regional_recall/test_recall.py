"""Small independent checks for the delayed recall experiment."""

import unittest
import numpy as np
from regionalization.trial import unpack
from .trial import TEST, TRAIN, heldout, world, pack
from .intervene import pick
from .replay import matrix, xgrid, winner, gate
from .long_delay import local_rule
from .disturbance import shocks, advance
from .budget import balanced
from .matched import additions
from .paths import path_counts


class RecallTests(unittest.TestCase):
    def test_degree_and_cycle_match(self):
        rng = np.random.default_rng(92)
        mask = rng.integers(0, 2, (32, 12)).astype(bool)
        mask[:2] = [[False] * 12, [True] * 12]
        frozen = mask.copy()
        alternative = balanced(mask, rng)
        np.testing.assert_array_equal(frozen, mask)
        np.testing.assert_array_equal(mask[:, :1], alternative[:, :1])
        np.testing.assert_array_equal(mask.sum(axis=1), alternative.sum(axis=1))
        self.assertTrue(np.any(mask != alternative))

    def test_specificity_at_equal_dose(self):
        ids = np.tile(np.arange(27), 2)
        source = np.zeros((len(ids), 4), dtype=np.int8)
        source[:9, :2] = 1
        candidates = [np.tile(np.arange(27) // 9 == k, (2, 1)) for k in range(3)]
        pair, removed = additions(source, candidates, ids, np.random.default_rng(1002))
        self.assertEqual(removed, 12)
        for state in pair.values():
            np.testing.assert_array_equal(state.sum(axis=0), [18] * 4)
            np.testing.assert_array_equal(state[:, ::2], state[:, 1::2])
            self.assertTrue(np.all(state >= source))

    def test_perfect_quartet_requires_external_sources_here(self):
        h = np.array([[1, 1, 0, 0], [1, 1, 0, 0], [0, 0, 1, 1], [0, 0, 1, 1]], dtype=np.int8)
        q = np.tile([[1, 0, 1, 0], [0, 1, 0, 1]], (2, 1)).astype(np.int8)
        y = np.array([0, 1, 1, 0])
        weights = np.eye(4, dtype=np.int32)[y]
        scores = (h * q).T @ weights
        none = matrix(np.empty((4, 0), dtype=np.int32))
        checks = path_counts(h, q, y, weights, h, none, scores)
        self.assertEqual(checks["perfect"], 1)
        self.assertEqual(checks["crossing_lemma"], 1)
        self.assertEqual(checks["impossible_inner"], 1)
        self.assertEqual(checks["impossible_outer"], 0)

    def test_blind_split(self):
        seed = 27031
        samples, inputs, pairs = world(seed)
        self.assertEqual(heldout(pairs).sum(), 8)
        self.assertEqual(len(set(pairs.ravel())), 4)
        development = {bytes(r) for r in samples[:, inputs.any(axis=(0, 1))]}
        taught = {bytes(r) for r in inputs[:TRAIN].reshape(-1, 128)}
        reserved = {bytes(r) for r in inputs[TRAIN:].reshape(-1, 128)}
        self.assertEqual(len(reserved), TEST * 10)
        self.assertTrue(taught.isdisjoint(reserved))
        channels = inputs.any(axis=(0, 1))
        self.assertTrue(
            development.isdisjoint(bytes(r[channels]) for r in inputs[TRAIN:].reshape(-1, 128))
        )
        arrays = xgrid(dict(n=128, seed=seed, pairs=pairs.tolist()))
        ix = arrays["quarter"]
        y = arrays["truth"][ix].reshape(-1, 4)
        np.testing.assert_array_equal(y, y[:, ::-1])
        self.assertTrue((y[:, 0] != y[:, 1]).all())
        self.assertEqual(np.count_nonzero(arrays["teach"][0][ix % 32]), 0)

    def test_packed_bits(self):
        bits = np.random.default_rng(42).integers(0, 2, (128, 19), dtype=np.uint8)
        np.testing.assert_array_equal(np.hstack([unpack(b) for b in pack(bits)]), bits.T)

    def test_graph_immutable(self):
        rng = np.random.default_rng(2)
        edges = np.array([[1, 2, 3], [0, 2, 3], [0, 1, 3], [0, 1, 2]], dtype=np.int32)
        original = edges.copy()
        inside = edges % 2 == 0
        for mask in pick(inside, rng):
            a = matrix(edges, mask)
            wanted = np.zeros((4, 4))
            for i, sources in enumerate(original):
                wanted[i, sources[mask[i]]] = 1
            np.testing.assert_array_equal(a.toarray(), wanted)
            np.testing.assert_array_equal(edges, original)

    def test_threshold_uses_local_neighbourhood(self):
        rng = np.random.default_rng(8)
        samples = rng.integers(0, 2, (16, 23), dtype=np.int8)
        a = matrix(np.array([rng.choice(16, 12, replace=False) for _ in samples]))
        initial = rng.integers(2, 9, (16, 1))
        fitted = local_rule(a, initial, samples)
        for i, counts in enumerate(a.toarray() @ samples):

            def cost(t):
                risks = [
                    sum((int(c) + d >= t) != bool(y) for d in (-1, 0, 1))
                    for c, y in zip(counts, samples[i])
                ]
                errors = sum((counts >= t) != samples[i])
                return 4 * errors + sum(r > 0 for r in risks), abs(t - initial[i, 0]), t

            self.assertEqual(fitted[i, 0], min(range(2, 9), key=cost))

    def test_query_and_ties(self):
        c = np.array([4, 0, 1, 2])
        q = np.array([0, 1, 1, 0])
        np.testing.assert_array_equal(gate(c, q, 3, "coincide"), [0, 0, 1, 0])
        np.testing.assert_array_equal(gate(c, q, 3, "integrate"), [1, 0, 1, 0])
        np.testing.assert_array_equal(
            winner(np.array([[4, 4, 0, 1], [9, 0, 8, 7], [0, 0, 0, 0]])), [-1, 0, -1]
        )

    def test_equal_activity_and_copy(self):
        source = np.zeros((100, 4), dtype=np.int8)
        source[:40] = 1
        variants = shocks(source, 1 - source, 6)
        for name, count in (("swap5", 4), ("swap20", 16)):
            h = variants[name]
            self.assertTrue((np.count_nonzero(h != source, axis=0) == count).all())
            np.testing.assert_array_equal(h[:, ::2], h[:, 1::2])
            np.testing.assert_array_equal(h.sum(axis=0), source.sum(axis=0))
            np.testing.assert_array_equal(advance(None, None, h, 8, "hold"), h)
        self.assertTrue(variants["distractor"].all())
        self.assertEqual(source.sum(), 160)
