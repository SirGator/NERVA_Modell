"""Thresholds, span integrity, conflict resolution and frozen end-to-end examples."""

from itertools import product, permutations
import os
from pathlib import Path
import random
import unittest

from .ask import prepare, choose_current, outputs
from .assessment import text_score
from .course import correct, RANKERS
from .decision import accept_boundary, advantage, choose, choose_one, switch
from .joint import simultaneous
from .passages import extract, normalized, passage, targets, train_span
from .selective import fit_boundaries


class ThresholdTests(unittest.TestCase):
    def test_strict_and_radius(self):
        row = [0.0, 0.75, 0.5]
        d, _ = advantage(row)
        self.assertEqual(choose_current(row, d), (0, 0.0))
        self.assertEqual(choose_current(row, 0), (1, 0.125))
        self.assertEqual(choose_current([1], 0), (0, None))
        self.assertEqual(choose_current([0, 1, 1], 0), (1, 0.0))
        with self.assertRaises(ValueError):
            advantage([0, 0.1])

    def test_sweep_against_enumeration(self):
        r = random.Random(211)
        for _ in range(120):
            scores = [[r.randrange(-3, 4) / 4 for _ in range(3)] for _ in range(11)]
            y = [[j for j in range(3) if r.randrange(4) == 1] for _ in scores]
            before = [row[:] for row in scores]

            def evaluate(t):
                picks = [switch(v, t) for v in scores]
                return (sum(k in a for k, a in zip(picks, y)), -sum(k != 0 for k in picks))

            cuts = {0} | {advantage(v)[0] for v in scores}
            best = choose_one(scores, y)["selected"]
            expected = max(map(evaluate, cuts))
            self.assertEqual((best["hits"], -best["switches"]), expected)
            self.assertEqual(evaluate(best["boundary"]), expected)
            self.assertEqual(scores, before)

    def test_preserve_first_on_tie(self):
        data = {k: [[0, 1], [0, 1]] for k in RANKERS}
        self.assertEqual(choose(data, [[0], [1]])["choice"], "first")

    def test_quota_includes_ties(self):
        result = accept_boundary([0, 0, 2, 1, -1, 20], [True] * 4 + [False] * 2)
        self.assertEqual(
            result, dict(boundary=0, required=3, positive=4, accepted=4, rejected_negative=1)
        )
        with self.assertRaises(ValueError):
            accept_boundary([4], [False])

    def test_weighted_sweep(self):
        values = [5, 4, 3, 2, 2, 2, 1]
        positive = [True] * 5 + [False] * 2
        for hit in product([True, False], repeat=5):
            best = fit_boundaries(values, positive, hit + (False, False))["best"]

            def score(t):
                mask = [v >= t for v in values]
                return 2 * sum(u and v for u, v in zip(mask, hit)) - 5 * sum(mask[5:]), -sum(mask)

            self.assertEqual((best["numerator"], -best["emitted"]), max(map(score, range(1, 7))))
            self.assertEqual(score(best["boundary"])[0], best["numerator"])


class TextTests(unittest.TestCase):
    def test_real_offsets(self):
        q = passage("At Köln,\r\nNia’s   red key.")
        self.assertEqual(extract(q, [3, 8]), "Nia’s   red key")
        self.assertEqual(normalized("The red-key!"), "redkey")
        y = targets(dict(id="a", answers=[dict(text="Köln", answer_start=3)]))
        self.assertEqual(train_span(q, y), [1, 2])
        self.assertEqual(correct("paragraph", q, dict(spans=[[0, 1], [1, 2]]), y), [1])
        y["answers"][0]["answer_start"] = 0
        with self.assertRaises(ValueError):
            train_span(q, y)
        with self.assertRaises(ValueError):
            extract(q, [-1, 1])

    def test_no_answer_and_unreachable(self):
        q = passage("Bristol.")
        y = targets(dict(id="a", answers=[]))
        self.assertEqual(text_score(None, y), (1, 1.0))
        self.assertEqual(text_score("Bristol", y), (0, 0.0))
        self.assertEqual(text_score("the", y), (1, 1.0))
        y = targets(dict(id="a", answers=[dict(text="Bri", answer_start=0)]))
        self.assertIsNone(train_span(q, y))
        self.assertEqual(correct("paragraph", q, dict(spans=[[0, 1]]), y), [])

    def test_limits(self):
        for text, qs in [
            (" ", ["Where?"]),
            ("Hello", []),
            ("Hello", [" "]),
            ("c " * 1025, ["?"]),
            ("a", ["a " * 65]),
        ]:
            with self.assertRaises(ValueError):
                prepare(text, qs, "paragraph")


class JointTests(unittest.TestCase):
    def test_all_subsets_and_permutations(self):
        x = [dict(tokens=["a", "b", "c", "d", "e"])] * 3
        for destinations in product(range(5), repeat=3):
            t = [
                dict(code=i, anchor=1, spans=[[i, i + 1], [j, j + 1]])
                for i, j in enumerate(destinations)
            ]
            picks = [1] * 3
            ok = simultaneous(x, t, picks)
            self.assertEqual(picks, [1] * 3)
            for take in product([0, 1], repeat=3):
                result = [t[i]["spans"][ok[i] * take[i]][0] for i in range(3)]
                self.assertEqual(len(set(result)), 3)
            for order in permutations(range(3)):
                self.assertEqual(
                    simultaneous(x, [t[i] for i in order], picks), [ok[i] for i in order]
                )

    def test_scope_and_competing_moves(self):
        x = [dict(tokens=["a", "b", "c"])] * 2
        t = [dict(code=i, anchor=1, spans=[[i, i + 1], [2, 3]]) for i in range(2)]
        self.assertEqual(simultaneous(x, t, [1, 1]), [0, 0])
        self.assertEqual(simultaneous(x, t, [1, 0]), [1, 0])
        for attr, value in [("code", 0), ("anchor", 2), ("spans", t[0]["spans"])]:
            other = dict(t[1], **{attr: value})
            self.assertEqual(simultaneous(x, [t[0], other], [1, 1]), [1, 1])
        self.assertEqual(simultaneous([x[0], dict(tokens=["d", "b", "c"])], t, [1, 1]), [1, 1])


KEYS = ("NERVA_LAB", "NERVA_REVISION", "NERVA_EVENTS", "NERVA_SELECTIVE")


@unittest.skipUnless(all(os.getenv(k) for k in KEYS), "requires the frozen experiment")
class FrozenTests(unittest.TestCase):
    def run_reader(self, text, qs, source, mode="immer", joint=False):
        group = prepare(text, qs, source)
        rows = outputs(*(Path(os.environ[k]) for k in KEYS), group, source, mode, joint)
        for r in rows:
            self.assertEqual(r["candidate"], r["proposals"][r["rank"] - 1])
            if r["answer"] is None:
                self.assertEqual((r["start"], r["end"]), (None, None))
            else:
                self.assertEqual(r["answer"], text[r["start"] : r["end"]])
        return [r["answer"] for r in rows]

    def test_gift(self):
        s = "Mira handed Taro a key."
        qs = [
            "Who handed someone something?",
            "Who did someone hand something to?",
            "What did someone hand someone?",
        ]
        self.assertEqual(self.run_reader(s, qs, "bank"), ["Mira", "Taro", "Taro"])
        self.assertEqual(self.run_reader(s, qs, "bank", joint=True), ["Mira", "Taro", "a key"])
        self.assertEqual(self.run_reader(s, ["What did Mira hand to Taro?"], "free"), ["a key"])

    def test_known_museum_errors(self):
        text = "Mira Chen founded the Northstar Museum in 1986. The museum is located in Bristol. In 2009, Taro Kim donated a silver key to the museum."
        qs = [
            "Who founded the Northstar Museum?",
            "When was the Northstar Museum founded?",
            "Where is the museum located?",
            "What did Taro Kim donate?",
            "Who designed the museum?",
            "When was the museum closed?",
        ]
        expected = ["Mira Chen", "1986", "Bristol", "a silver", "Mira Chen", "1986"]
        self.assertEqual(self.run_reader(text, qs, "paragraph", "normal"), expected)
        expected[3] = None
        self.assertEqual(self.run_reader(text, qs, "paragraph", "vorsichtig"), expected)


if __name__ == "__main__":
    unittest.main()
