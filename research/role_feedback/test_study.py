"""Independent small cases for return signals, sequence training and the application."""

from itertools import product
import json
import os
from pathlib import Path
import subprocess
import unittest

import numpy as np
from capability_lab.choice import call
from role_memory.signals import legal
from .application import evaluate, positions
from .ask import parse_text, present, titles
from .assessment import bound, paired, transitions
from .choice import choose, margin, path_score
from .circuit import gaps, quantize, request, respond, route, shuffle
from .context import offer
from .corpus import parse_mtop
from .fit import describe
from .offers import classify, four, two_paths
from .selection import priority, select


def sample_row():
    tokens = ["Öl", "für", "Köln", "?"]
    starts = [0, 4, 9, 14]
    spans = [dict(start=p, length=len(t.encode())) for p, t in zip(starts, tokens, strict=True)]
    return [
        "key",
        "IN:GET",
        "9:14:SL:CITY,0:3:SL:ITEM,9:14:SL:CITY",
        "Öl für Köln?",
        "domain",
        "de",
        "[IN:GET [IN:INNER x]]",
        json.dumps(dict(tokens=tokens, tokenSpans=spans)),
    ]


class Inputs(unittest.TestCase):
    def test_offsets_and_duplicate(self):
        q, truth, nested = parse_mtop("\t".join(sample_row()).encode(), True)
        self.assertTrue(nested)
        self.assertEqual(truth, ("GET", [(0, 1, "ITEM"), (2, 3, "CITY")]))
        self.assertEqual(positions(q, truth[1]), [(0, 2, "ITEM"), (7, 11, "CITY")])
        self.assertEqual(q.fragment(1, 3), "für Köln")
        self.assertEqual(q, parse_text("Öl für Köln?", key="key"))

    def test_labels_not_required(self):
        fields = sample_row()
        expected = parse_mtop("\t".join(fields).encode())
        for i in (1, 2, 4, 5, 6):
            fields[i] = "???"
        actual = parse_mtop("\t".join(fields).encode())
        self.assertEqual(expected, actual)
        self.assertEqual(actual[1:], (None, None))
        with self.assertRaises(ValueError):
            parse_mtop("\t".join(fields).encode(), True)

    def test_tampered_words(self):
        fields = sample_row()
        fields[3] = "Öl für Bonn?"
        with self.assertRaises(ValueError):
            parse_mtop("\t".join(fields).encode())

    def test_roles_hide_word_forms(self):
        q = parse_text("Öl für Köln?")
        spans = [[(0, 1, "ITEM"), (2, 3, "CITY")]]
        roles = ["CITY", "ITEM"]

        def view(name, shift=0):
            return describe([q], spans, roles, name, shift)[0].text

        self.assertEqual(view("typed"), "㐁 für 㐀 ?")
        self.assertEqual(view("typed", 1), "㐀 für 㐁 ?")
        self.assertEqual(view("roles"), "㐁 㐀")
        self.assertEqual(view("generic").split()[0], view("generic").split()[2])
        self.assertEqual(describe([q], [[]], roles, "roles")[0].text, "")
        with self.assertRaises(ValueError):
            describe([q], [[(0, 2, "ITEM"), (1, 3, "CITY")]], roles, "typed")

    def test_punctuation_and_reserved_input(self):
        self.assertEqual(parse_text("Ärger?", separated=True).terms, ("ärger?",))
        self.assertEqual(parse_text("Ärger?", "massive").terms, ("ärger",))
        self.assertRaises(ValueError, parse_text, "Wie 㐀")
        self.assertRaises(ValueError, parse_text, "...")
        self.assertRaises(ValueError, parse_text, "Wie", "massive", True)

    def test_locations_and_argument_positions(self):
        line = parse_text("In München?")
        r = present(line, [0, [[1, 2, "LOCATION"]]], {}, ["GET_LOCATION"], "mtop", False)
        self.assertNotIn("decision", r)
        self.assertEqual(
            evaluate(line, r, {"local": ("GET_LOCATION", [(1, 2, "LOCATION")])}),
            (True, True, True, 2, 2),
        )
        r["arguments"][0]["text"] = "Köln"
        self.assertRaises(ValueError, evaluate, line, r, {"local": ("GET_LOCATION", [])})

    def test_alphabets(self):
        self.assertEqual(tuple(map(len, titles("mtop"))), (113, 74))
        self.assertEqual(tuple(map(len, titles("massive"))), (60, 55))


class Offers(unittest.TestCase):
    def test_strongest_competitor(self):
        self.assertEqual(margin([4, 3, 7], 0), -3)
        self.assertEqual(margin([4, 3, 7], 2), 3)
        self.assertEqual(margin([4, 3, 7], None), 0)

    def test_exact_top_two_with_ties(self):
        rng = np.random.default_rng(15005)
        m = 5
        for n in (1, 2, 3, 4):
            paths = list(product(range(m), repeat=n))
            for bound_value in (0, 1, 2, 3):
                for _ in range(3):
                    scores = rng.integers(-bound_value, bound_value + 1, (n, m)).astype(float)
                    edges = legal(
                        rng.integers(-bound_value, bound_value + 1, (m + 1, m)).astype(float)
                    )

                    def ranking(p):
                        value = sum(
                            scores[j, t] + edges[m if j == 0 else p[j - 1], t]
                            for j, t in enumerate(p)
                        )
                        return -value, p[::-1]

                    expected = sorted(paths, key=ranking)[:2]
                    self.assertEqual(two_paths(scores, edges), [list(p) for p in expected])
                    for p in expected:
                        self.assertEqual(path_score(scores, edges, p), -ranking(p)[0])

    def test_rank_and_abstention(self):
        self.assertEqual(four([2.0, 1.0, 3.0, 1.0, 1.0]), [2, 0, 1, 3])
        self.assertEqual(four([2.0, 1.0, 2.0, 1.0]), [None] * 4)

    def test_disjoint_gain(self):
        q = parse_text("In Köln")
        cases = [[0, []], [1, []], [0, [[1, 2, "A"]]], [1, [[1, 2, "A"]]], [2, []], [3, []]]

        def category(label, spans):
            return classify(q, cases, {"local": (label, spans)}, list("abcd"))

        self.assertEqual(category("a", [(1, 2, "A")]), ("count", False, True, False))
        self.assertEqual(category("c", []), ("absent", False, False, True))
        self.assertEqual(category("b", []), ("exact", True, False, False))
        cases[0][1] = [[1, 2, "B"]]
        self.assertEqual(category("a", [(1, 2, "A")]), ("type", False, True, False))
        self.assertEqual(category("a", [(0, 2, "A")]), ("boundary", False, False, False))
        cases[4][0] = 0
        with self.assertRaises(ValueError):
            category("a", [])


class Return(unittest.TestCase):
    def test_offer(self):
        self.assertEqual(offer([0.0, -1.0, 2.0, 0.0]), (2, 0))
        self.assertEqual(offer([1.0, 1.0 + 1e-7]), (None, None))
        self.assertRaises(ValueError, offer, [0.0, float("nan")])

    def test_positive_direction_and_clipping(self):
        self.assertEqual(quantize(1.5 / 1024), 2)
        self.assertEqual(quantize(-0.5 / 1024), 0)
        self.assertEqual(quantize(-64), -65535)
        self.assertEqual(quantize(64), 65535)
        self.assertRaises(ValueError, quantize, float("inf"))
        self.assertEqual(gaps([[2.0, 1.0], [1.0, 2.0]], [(0, 1), (None, None)]), [-1024, 0])
        self.assertEqual(gaps([[2.0, 1.0]], [(0, 1)], True), [1024])

    def test_four_orbits(self):
        signals = dict(first=[[0, []]] * 4 + [[None, []]])
        events = dict(
            bits=dict(
                typed=[False, False, True, True, False],
                other_matched=[False, True, False, True, False],
            )
        )
        self.assertEqual(
            transitions(signals, events),
            ["both_first", "two_fixed", "cycle", "both_second", "abstain"],
        )

    def test_transfer(self):
        first = [0, [[0, 1, "A"]]]
        second = [1, [[1, 2, "B"]]]
        row = dict(first=[first], second=[second])
        self.assertEqual(route(row, [False]), [first])
        self.assertEqual(route(row, [True]), [second])
        self.assertEqual(route(row, [True], False), [[1, first[1]]])
        self.assertRaises(ValueError, route, dict(first=[first], second=[first]), [True])

    def test_control_and_grid(self):
        rows = [parse_text("Test", key=str(i)) for i in range(7)]
        values = list(range(7))
        other = shuffle(rows, values)
        self.assertEqual(sorted(other), values)
        self.assertTrue(all(x != y for x, y in zip(values, other, strict=True)))
        self.assertLess(
            priority(dict(full=4, changes=1, gain=2, hold=1)),
            priority(dict(full=4, changes=2, gain=1, hold=0)),
        )
        self.assertRaises(ValueError, request, dict(signals={"typed": []}), "typed", 3, 0)

    def test_exact_zero_harm_boundary(self):
        a, b = np.array([0, 2, 1, 1, 3]), np.array([2, 4, -1, 4, 1])
        first = np.array([True, True, False, False, False])
        second = np.array([False, False, True, True, True])
        report = bound(a, b, first, second)
        for g in range(33):
            v = g * b - 8 * a
            safe = [h for h in range(129) if not ((v > h) & first).any()]
            chosen = report["gains"][str(g)]
            self.assertEqual(chosen["guard"], min(safe))
            self.assertEqual(chosen["reachable"], max(int(((v > h) & second).sum()) for h in safe))
        self.assertRaises(ValueError, bound, a, b, first, first)

    def test_repeated_group(self):
        a = np.array([[1], [0]])
        result = paired(a, 1 - a, ["x", "x"])
        self.assertEqual((result["groups"], result["won"], result["lost"]), (1, 1, 1))
        self.assertEqual(result["interval"], [0.0, 0.0])


def enumerate_updates(job):
    """Independent exhaustive search with explicit contact matrices and temporal mean."""
    m = job["outputs"]
    w = np.zeros((job["inputs"], m))
    history = []
    for epoch in job["rounds"]:
        for i in epoch:
            pairs = job["sentences"][i]
            gold = tuple(y for _, y in pairs)

            def counts(path):
                a = np.zeros_like(w)
                p = m
                for (active, _), j in zip(pairs, path, strict=True):
                    for row in active + job["predecessors"][p]:
                        a[row, j] += 1
                    p = j
                return a

            def objective(path):
                return np.sum(w * counts(path)) + sum(
                    x != y for x, y in zip(gold, path, strict=True)
                )

            paths = (
                p
                for p in product(range(m), repeat=len(gold))
                if all(
                    j % 2 or j == 0 or k in (j - 1, j)
                    for k, j in zip((m,) + p[:-1], p, strict=True)
                )
            )
            competitor = min(paths, key=lambda p: (-objective(p), p[::-1]))
            delta = counts(gold) - counts(competitor)
            norm = np.sum(delta**2)
            if norm:
                w += delta * min(1, (objective(competitor) - objective(gold)) / norm)
            history.append(w.copy())
    return np.mean(history, axis=0)


@unittest.skipUnless(os.getenv("NERVA_LAB"), "native NERVA executable")
class Native(unittest.TestCase):
    def setUp(self):
        self.binary = Path(os.environ["NERVA_LAB"])

    def test_second_path_without_intent_change(self):
        a = [0, []]
        b = [0, [[0, 1, "CITY"]]]
        bundle = dict(
            models="model", first=[a, a], second=[b, b], gap=[2, 2], signals={"typed": [2, 3]}
        )
        policy = dict(models="model", selected={"typed": dict(gain=8, hold=0)}, deployed="typed")
        ans, changes = choose(self.binary, bundle, policy)
        self.assertEqual(ans["silent"], [a, a])
        self.assertEqual(ans["deployed"], [a, b])
        self.assertEqual(changes["typed"], 1)
        with self.assertRaises(ValueError):
            choose(self.binary, bundle, dict(policy, models="other"))

    def test_categories_of_signal(self):
        jobs = [
            dict(
                op="feedback",
                gain=g,
                hold=h,
                gaps=list(product((0, 1, 65535), (-65535, -1, 0, 1, 65535))),
            )
            for g in (0, 1, 32)
            for h in (0, 1, 65535)
        ]
        results = respond(self.binary, jobs)
        self.assertEqual(len(results), 9)
        self.assertFalse(any(results[0]))
        self.assertTrue(any(results[-1]))

    def test_keep_first_when_no_gain(self):
        q = parse_text("Köln")
        signals = {key: [600] for key in ("typed", "stable", "neutral", "generic", "roles")}
        bundle = dict(
            first=[[0, []]], second=[[1, []]], gap=[0], signals=signals, models="", inputs=""
        )
        selected = select(self.binary, [q], bundle, {q.key: ("first", [])}, ["first", "second"])
        self.assertEqual(selected["deployed"], "silent")

    def test_native_average_against_exhaustive_search(self):
        job = dict(
            op="trajectory",
            inputs=8,
            outputs=5,
            predecessors=[[i] for i in range(2, 8)],
            sentences=[[[[0], 1], [[0], 2], [[1], 0]], [[[1], 3], [[0, 1], 4]]],
            rounds=[[0, 1], [1, 0]],
        )
        (result,) = call(self.binary, "allocate", [job])
        state = np.zeros((8, 5))
        for i, row in enumerate(result["state"]["rows"]):
            for j, value in row:
                state[i, j] = value
        np.testing.assert_allclose(state, enumerate_updates(job), atol=2e-6)


@unittest.skipUnless(os.getenv("NERVA_FEEDBACK_CLI"), "trained application")
class Local(unittest.TestCase):
    def query(self, *args):
        return json.loads(
            subprocess.check_output(
                [os.environ["NERVA_FEEDBACK_CLI"], "--json", "--erklaeren", *args]
            )
        )

    def test_location_switch(self):
        out = self.query("Wo in Berlin arbeitet Jana?")
        self.assertTrue(out["decision"]["switched"])
        self.assertEqual(
            (out["decision"]["first"], out["intent"]), ("GET_EMPLOYER", "GET_LOCATION")
        )
        self.assertEqual([x["text"] for x in out["arguments"]], ["Berlin", "Jana"])

    def test_massive(self):
        out = self.query("--massive", "Spiele Musik von Adele")
        self.assertEqual(out["intent"], "play_music")
        self.assertEqual(out["arguments"][0]["text"], "Adele")


if __name__ == "__main__":
    unittest.main()
