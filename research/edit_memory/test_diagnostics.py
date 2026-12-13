"""Small independent checks of the retrieval controls and online regression."""

import unittest
import numpy as np
from . import controls, online


class Diagnostics(unittest.TestCase):
    def test_duplicates_and_ties(self):
        with self.assertRaises(ValueError):
            controls.Characters(["a", "a"])
        for words in (["rot", "blau"], ["blau", "rot"]):
            result = controls.Characters(words).query("xyz", verify=True)
            self.assertEqual(words[result["hybrid"]], "blau")
            self.assertEqual(result["lex"], 0)

    def test_multiset_postings(self):
        keys = ["aaaaa", "abab", "aaaaab", "aba", "a"]
        bank = controls.Characters(keys)
        for k in keys:
            event = bank.query(k, verify=True)
            self.assertEqual(event["exact"], keys.index(k))
            self.assertEqual(event["lex"], 2**20)

    def test_recursive_equations_at_every_step(self):
        rng = np.random.default_rng(42)
        x = rng.random((75, 34))
        x[:, 0] = 1.0
        x[:, 8] = x[:, 5]
        y = 2 * rng.integers(2, size=len(x)) - 1
        for alpha in (0.01, 10.0):
            rule = online.Recursive(alpha)
            gram = alpha * np.diag([0.0] + [1.0] * 33)
            signal = np.zeros(34)
            for row, label in zip(x, y, strict=True):
                rule.add(row, label)
                gram += np.outer(row, row)
                signal += row * label
                np.testing.assert_allclose(gram @ rule.p, np.eye(34), atol=1e-8, rtol=0.0)
                np.testing.assert_allclose(gram @ rule.w, signal, atol=1e-8, rtol=0.0)
                config = rule.freeze()
                self.assertLessEqual(sum(map(abs, config["weights"])), 65535)
                self.assertLessEqual(
                    abs(row @ config["weights"] - config["scale"] * (row @ rule.w)), 17.0
                )

    def test_bad_training_inputs(self):
        for alpha in (0.0, -1.0, float("nan")):
            with self.assertRaises(ValueError):
                online.Recursive(alpha)
        for row, y in (([0.0, 1.0], 1), ([1.0, np.inf], 1), ([1.0, 0.0], 0)):
            with self.assertRaises(ValueError):
                online.Recursive(1.0).add(np.asarray(row), y)


if __name__ == "__main__":
    unittest.main()
