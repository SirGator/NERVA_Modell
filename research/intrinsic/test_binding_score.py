"""Small exhaustive and adversarial checks of the passive H128 statistics."""
from itertools import permutations
from unittest import TestCase

from .binding_score import TRAIN, PORTS, contrast, initial


class BindingTest(TestCase):
    def test_silence_and_shared_bias(self):
        for slot in (None, "spc", "ret", "l"):
            row = contrast(dict.fromkeys(TRAIN, [slot, "p"]))
            self.assertEqual((row["D"], row["histogram"], row["absolute_at_least"]), (0, {0: 812}, 812))
        self.assertIsNone(initial({"slots": [None]*16}))
        self.assertEqual(initial({"slots": [None, None, "backspace", "l"]}), "backspace")

    def test_extreme(self):
        forward, backward = ["l", "p"], ["p", "l"]
        row = contrast(dict(zip(TRAIN, (forward, backward, backward, forward))))
        self.assertEqual((row["D"], row["absolute_at_least"]), (8, 2))
        self.assertEqual(row["histogram"], {-8: 1, -4: 54, 0: 702, 4: 54, 8: 1})

    def test_only_crossed_changes(self):
        pairs = dict.fromkeys(TRAIN, ["l", "p"])
        pairs["crossed"] = ["p", "l"]
        self.assertEqual(contrast(pairs)["D"], 4)

    def test_independent_expansion(self):
        pairs = dict(zip(TRAIN, (["w", None], ["d", "w"], ["l", "l"], ["p", "ret"])))
        values = []
        for a, b in permutations(PORTS, 2):
            def mark(key):
                return int(key == a)-int(key == b)
            values.append(sum(s*(mark(x)-mark(y)) for s, (x, y) in zip([1, -1, -1, 1], pairs.values())))
        self.assertEqual(contrast(pairs)["histogram"], {k: values.count(k) for k in set(values)})

    def test_invalid_key_or_missing_pair(self):
        with self.assertRaises(ValueError):
            contrast(dict.fromkeys(TRAIN, ["ls", "p"]))
        with self.assertRaises(ValueError):
            contrast(dict.fromkeys(TRAIN[:3], ["l", "p"]))
