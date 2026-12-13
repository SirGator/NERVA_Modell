"""Exact controls for self-organization, fixed assignments and the downstream reader."""

from collections import Counter
from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
from math import sqrt
import os
from pathlib import Path
import subprocess
import unittest

import numpy as np
from role_feedback.ask import parse_text
from role_feedback.choice import path_score
from role_memory.corpus import Line, decode, encode
from role_memory.signals import legal
from segment_memory.fit import mirror
from . import bound, context, currents, drift, features, learn, stability, study, train


class Profiles(unittest.TestCase):
    def test_only_shared_frames(self):
        sentences = [("vor", "a", "nach")] * 4 + [("vor", "b", "nach")] * 2
        counts, words, vocab, patterns = learn.profiles(sentences)
        a = {vocab[i] for i in patterns[words.index("a")]}
        self.assertEqual(counts["a"], 4)
        for k in range(2):
            self.assertIn(repr(((0, "vor", "nach"), k)), a)
        self.assertNotIn(repr(((0, "vor", "nach"), 2)), a)
        self.assertIn(repr(((-2, None), 0)), a)
        self.assertEqual(learn.profiles(sentences[::-1]), (counts, words, vocab, patterns))
        self.assertEqual(learn.profiles([("nur",)] * 8)[1:], ([], [], []))

    def test_cap_and_width(self):
        data = [(str(i), w) for i in range(140) for w in "xy"]
        _, words, vocab, rows = learn.profiles(data)
        self.assertEqual(len(rows[words.index("x")]), 128)
        self.assertGreaterEqual(len(vocab), 128)
        self.assertEqual(learn.mass([0]), 10)
        self.assertEqual(learn.mass(range(128)), 1)
        self.assertLess(10000 * 10 * learn.MAX_WIDTH, 2**24)

    def test_exact_ties(self):
        self.assertEqual(learn.winner([1, 2, 0], [1, 4, 0], 1), 1)
        self.assertEqual(learn.winner([1, 2, 0], [1, 4, 0], 2), 0)
        self.assertEqual(learn.winner([0, 0], [0, 1], 1), 1)
        rng = np.random.default_rng(433)
        for _ in range(200):
            votes = rng.integers(0, 7, 9).tolist()
            squares = [a * a + b for a, b in zip(votes, rng.integers(0, 20, 9).tolist())]
            previous = int(rng.integers(9))
            values = [Fraction(a * a, b or 1) for a, b in zip(votes, squares)]
            expected = previous if values[previous] == max(values) else values.index(max(values))
            self.assertEqual(learn.winner(votes, squares, previous), expected)

    def test_center_and_replay(self):
        net, norms = learn.sums([[0], [0, 1], [1]], [0, 0, 1], 3, 2)
        self.assertEqual(net, dict(outputs=3, rows=[[[0, 17]], [[0, 7], [1, 10]]]))
        self.assertEqual(norms, [338, 100, 0])
        trace = dict(size=2, seeds=[0, 1], labels=[[0, 1]])
        self.assertEqual(
            stability.represent([[0], [1]], trace, 2), "2 2 2 1\n10 0\n10 1\n0 1\n0 1\n"
        )

    def test_strict_progress_or_fixed(self):
        cues = [[0], [1], [0, 2], [0, 1], [1, 2], [1, 2]]
        for old in product(range(2), repeat=len(cues)):
            net, norms = learn.sums(cues, old, 2, 3)

            def currents_for(q):
                return [sum(dict(net["rows"][i]).get(k, 0) for i in q) for k in range(2)]

            new = tuple(learn.winner(currents_for(q), norms, p) for q, p in zip(cues, old))
            if new != old:
                _, after = learn.sums(cues, new, 2, 3)
                self.assertGreater(sum(map(sqrt, after)), sum(map(sqrt, norms)))


class Readout(unittest.TestCase):
    def test_control(self):
        bank = dict(
            counts={str(i): 1 + i % 3 for i in range(60)},
            groups={str(i): [i % 2, i % 8] for i in range(60)},
        )
        frozen = deepcopy(bank)

        def totals(d):
            return Counter((bank["counts"][w], *p) for w, p in d.items())

        for seed in features.SHUFFLES:
            other = features.shuffled(bank, str(seed))
            self.assertNotEqual(other, bank["groups"])
            self.assertEqual(totals(other), totals(bank["groups"]))
            self.assertEqual(other, features.shuffled(bank, str(seed)))
        self.assertEqual(bank, frozen)
        with self.assertRaises(ValueError):
            features.shuffled(bank, "unregistered")

    def test_local_scope(self):
        q = parse_text("neu alt neu")
        bank = dict(counts={"alt": 6}, groups={"alt": [1, 2]}, sizes=[4, 8])
        stored = deepcopy(bank)
        attempt = [(3, 6), (0, 1), (2, 0)]
        self.assertEqual(context.sequence(q, bank, attempt, 0), ([(3, 6), (1, 2), (2, 0)], 2))
        self.assertEqual(context.sequence(q, bank, attempt, 0, True), ([(1, 2), (1, 2), (0, 4)], 2))
        self.assertEqual(
            context.sequence(q, bank, [None] * 3, 0), ([(-1, -1), (1, 2), (-1, -1)], 0)
        )
        self.assertEqual(bank, stored)

    def test_lexical_and_categorical(self):
        q = parse_text("Morgen in Köln")
        counts = {"in": 40, "morgen": 2}
        groups = {"morgen": [1, 4], "in": [0, 3]}
        a = features.active(q, 2, counts, {})
        b = features.active(q, 2, counts, groups)
        c = list(features.channels([(1, 4), (0, 3), (-1, -1)], 2))
        for x, y, z in zip(a, b, c, strict=True):
            self.assertEqual(y, x + z)
            self.assertEqual(len(set(y)), len(y))
        self.assertIn("C" + repr((1, "near", 2, -1)), c[-1])
        self.assertIn("C" + repr((1, "near", 3, -2)), c[-1])

    def test_unicode_case_intervention(self):
        q = Line("k", "İ  Straße", ("i̇", "strasse"), ((0, 1), (3, 9)))
        changed = train.lowercase(q)
        self.assertEqual(changed.terms, q.terms)
        self.assertEqual(changed.fragment(0, 1), "i̇")
        self.assertEqual(changed.fragment(1, 2), "straße")
        self.assertEqual(q.fragment(1, 2), "Straße")
        self.assertEqual(train.lowercase(changed), changed)

    def test_development_ties(self):
        options = [dict(quarter=j, offset=k, full=12) for j, k in ((2, 0), (1, 1), (1, -1))]
        best, mode = study.choices({m: options for m in features.READERS})
        self.assertEqual(mode, "wide")
        self.assertEqual(best["wide"], options[-1])
        options.append(dict(quarter=0, offset=0, full=12))
        self.assertEqual(study.choices({m: options for m in features.READERS})[1], "original")

    def test_three_readers_exhaustive(self):
        rng = np.random.default_rng(16)
        m = 5
        names = ["person", "zeit"]
        for n in range(1, 5):
            q = Line("k", "", tuple(range(n)), ())
            a, b, x = rng.normal(size=(3, n, m))
            e, g, t = rng.normal(size=(3, m + 1, m))
            old = dict(a=a, b=b, e=e, g=g)
            clean = x.copy()
            paths = []
            for p in product(range(m), repeat=n):
                f = path_score(a, legal(e), p)
                if np.isfinite(f):
                    spans = decode(p, names)
                    r = encode(q, mirror(n, spans), names)
                    paths.append((f, path_score(b, g, r), path_score(x, t, p), p.count(0), spans))
            for j, k in product(range(5), (-2, -1, 0, 1)):
                cfg = dict(roles=names, outer=dict(quarter=1))
                ((intent, selected),) = currents.combine([q], [7], cfg, old, (x, t), j, k)
                _, expected = max(
                    ((4 - j) * (3 * left + right) + 4 * j * (extra + outside * k / 8), spans)
                    for left, right, extra, outside, spans in paths
                )
                self.assertEqual(
                    (intent, list(map(tuple, selected))), (7, list(map(tuple, expected)))
                )
            self.assertTrue(np.array_equal(clean, x))


class Information(unittest.TestCase):
    def test_dictionary_intervention(self):
        old = dict(
            groups={"in": [0, 0], "hier": [1, 1]},
            counts={"in": 5, "hier": 2},
            source="same",
            sizes=[2, 2],
        )
        new = deepcopy(old)
        new["groups"]["hier"][0] = 0
        rows = [parse_text("in Nordstadt"), parse_text("Hier und hier")]
        self.assertEqual(drift.affected(rows, old, new), (1, [0, 2]))
        crossed = dict(aa=[1, 2], ab=[1, 9], ba=[0, 5], bb=[0, 4])
        drift.verify(crossed, [0, 2])
        crossed["ab"][0] = 3
        with self.assertRaises(ValueError):
            drift.verify(crossed, [0, 2])
        new["counts"]["in"] += 1
        with self.assertRaises(ValueError):
            drift.affected(rows, old, new)

    def test_ceiling_by_exhaustion(self):
        keys = [0, 0, 1, 0, 1, 2]
        for targets in product(range(3), repeat=len(keys)):
            table, summary = bound.majority(keys, targets)
            maximum = max(
                sum(f[x] == y for x, y in zip(keys, targets)) for f in product(range(3), repeat=3)
            )
            self.assertEqual(summary["ceiling"], maximum)
            self.assertEqual(summary["errors"], len(keys) - maximum)
            if targets[2] != targets[4]:
                self.assertEqual(table[1], min(targets[2], targets[4]))
        with self.assertRaises(ValueError):
            bound.majority(keys, [1])

    def test_missing_types_and_sentence_identity(self):
        rows = [parse_text("in Nordstadt", key="old"), parse_text("in Südstadt", key="new")]
        views = dict(bound.views(rows, {"pair": {"in": [2, 1]}}))
        self.assertEqual(views["pair"], [(2, 1), (-1, -1)] * 2)
        self.assertNotEqual(views["word"][1], views["word"][3])
        self.assertNotEqual(views["triple"][0], views["triple"][2])
        self.assertNotEqual(views["sentence"][0], views["sentence"][1])
        other = [parse_text(q.text, key="arbitrary") for q in rows]
        self.assertEqual(views["sentence"], dict(bound.views(other, {}))["sentence"])


class Application(unittest.TestCase):
    @unittest.skipUnless(os.getenv("NERVA_LAB"), "requires fast_memory")
    def test_native(self):
        binary = Path(os.environ["NERVA_LAB"])
        cues = [[0], [0, 2], [1, 2], [1]]
        state, norms = learn.sums(cues, [0, 0, 1, 1], 2, 3)
        self.assertEqual(learn.assign(binary, cues, state, norms, [1, 1, 0, 0]), [0, 0, 1, 1])
        words = list("abcd")
        one = learn.learn(binary, words, dict.fromkeys(words, 3), cues, 3, 2)
        two = learn.learn(binary, words, dict.fromkeys(words, 3), cues, 3, 2)
        self.assertEqual(one, two)
        self.assertEqual(one["frames"][-1]["pending"], 0)
        self.assertEqual(context.propose(binary, [parse_text("neu")], {"vocab": []}), [[None]])

    @unittest.skipUnless(os.getenv("NERVA_CATEGORY_CLI"), "requires local application")
    def test_application(self):
        cli = os.environ["NERVA_CATEGORY_CLI"]
        text = "Wie wird das Wetter morgen in Zwicklingen?"

        def ask(*args):
            return json.loads(subprocess.check_output([cli, "--json", "--erklaeren", *args]))

        row = ask("--massive", "--sicht", "situation", text)
        self.assertEqual(row["intent"], "weather_query")
        self.assertEqual([x["text"] for x in row["arguments"]], ["morgen", "Zwicklingen"])
        last = row["decision"]["groups"][-1]
        self.assertEqual((last["count"], last["stored"]), (0, None))
        self.assertIsNotNone(last["used"])
        self.assertEqual(last["local"], last["used"])
        before = ask("--massive", "--sicht", "bisher", text)
        self.assertEqual(before["arguments"], row["arguments"])
        self.assertIsNone(before["decision"]["groups"][-1]["used"])
        selection = ask("Erinnere mich daran, Oma morgen anzurufen")
        self.assertEqual(selection["decision"]["reader"], "wide")
        self.assertTrue(all(x["used"] is None for x in selection["decision"]["groups"]))
