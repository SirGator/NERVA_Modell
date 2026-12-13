"""Small independent oracles, representation controls and optional CLI integration."""

from collections import Counter
from itertools import product
import json
import os
import sqlite3
import subprocess
import unittest

import numpy as np
from role_feedback.ask import parse_text
from role_feedback.choice import path_score
from role_memory.corpus import Line, decode, encode
from role_memory.signals import legal

from . import ask, diagnosis, index, joining, limits, pack, trees
from .decode import Joint
from .expand import Reader
from .fit import flipped, mirror


class Boundaries(unittest.TestCase):
    def test_reflection(self):
        for size in range(1, 8):
            marks = [(a, b, "x") for a in range(size) for b in range(a + 1, size + 1)]
            for mark in marks:
                self.assertEqual(mirror(size, mirror(size, [mark])), [mark])
        q = parse_text("Süß, aber kühl")
        self.assertEqual(flipped(flipped(q)), q)
        self.assertEqual(mirror(4, [(0, 1, "a"), (1, 3, "a")]), [(1, 3, "a"), (3, 4, "a")])
        with self.assertRaises(ValueError):
            mirror(2, [(0, 3, "a")])

    def test_joint_exhaustive(self):
        # Enumerate ordinary legal forward label strings. Generate their reverse
        # through spans, independently of the paired decoder's state numbering.
        rng = np.random.default_rng(42)
        for m, n, share in product((3, 5, 7), range(1, 5), (0, 0.25, 0.5, 0.75, 1)):
            names = list(range(m // 2))
            q = Line("q", "", tuple(range(n)), ())
            a, b = [rng.normal(size=(n, m)) for _ in range(2)]
            e, g = [rng.normal(size=(m + 1, m)) for _ in range(2)]
            x, y, s = Joint(e, g, share).path(a, b)
            lt = legal(e)
            scores = []
            for p in product(range(m), repeat=n):
                f = path_score(a, lt, p)
                if np.isfinite(f):
                    r = encode(q, mirror(n, decode(p, names)), names)
                    scores.append(((1 - share) * f + share * path_score(b, g, r), list(p), r))
            best = max(scores)
            self.assertAlmostEqual(s, best[0])
            self.assertEqual((x, y), best[1:])

    def test_third_winner(self):
        # Each direction favors a different role over outside. Both dislike
        # the other role enough to make outside the best shared decision.
        e = np.zeros((6, 5))
        a, b = np.array([[2.0, 3.0, 100.0, 0.0, 100.0]]), np.array([[2.0, 0.0, 100.0, 3.0, 100.0]])
        self.assertEqual([Joint(e, e, p).path(a, b)[0] for p in (0, 1, 0.5)], [[1], [3], [0]])
        with self.assertRaises(ValueError):
            Joint(e, e, 1.1)

    def test_empty_and_ties(self):
        t = np.zeros((4, 3))
        dp = Joint(t, t, 0.5)
        with self.assertRaises(ValueError):
            dp.path(t[:0], t[:0])
        self.assertEqual(dp.path(t, t), ([0] * 4, [0] * 4, 0.0))


class Representation(unittest.TestCase):
    def test_new_combinations_and_new_children_are_different(self):
        def case(parent, role, value):
            c = trees.node("Call", [trees.literal(role, (value,))])
            return trees.node(parent, [trees.nested("task", c)])

        known = [case("A", "B", "x"), case("C", "D", "y")]
        targets = {"1": case("A", "D", "y"), "2": case("C", "E", "x"), "3": case("A", "B", "z")}
        lines = [parse_text("test", key=k) for k in targets]
        pieces = diagnosis.strata(
            lines, targets, known, dict(all=[0, 1, 2], nested=[0, 1, 2], strict=[0, 1])
        )
        self.assertEqual(pieces["recombined"], [0])
        self.assertEqual(pieces["new_rule"], [1])
        self.assertEqual(pieces["seen_form"], [2])
        self.assertEqual(pieces["new_child"], [1, 2])
        self.assertEqual(pieces["strict_new_child"], [1])

    def test_tree_order_multiplicity_and_content(self):
        t = trees.parse("[IN:R [SL:X B A ] [SL:Y [IN:Q ] ] [SL:X B A ] ]")
        x = trees.literal("X", ("b", "a"))
        y = trees.nested("Y", trees.node("Q", []))
        self.assertEqual(t, trees.node("R", [y, x, x]))
        self.assertNotEqual(t, trees.node("R", [x, y]))
        self.assertNotEqual(t, trees.parse("[IN:R [SL:X A B ] [SL:X B A ] [SL:Y [IN:Q ] ] ]"))
        self.assertEqual(trees.depth(t), 2)
        self.assertEqual(list(trees.leaves(t)), [("b", "a")] * 2)
        self.assertEqual(trees.parse("[IN:I [SL:A Gru\u0308ße ] ]")[1][0][1], ("grüsse",))

    def test_reject_partial_tree(self):
        for bad in (
            "",
            "[IN:R",
            "[IN:R [SL:R ] ]",
            "[IN:R [SL:C [IN:I ] X ] ]",
            "[IN:A [SL:B C ]",
            "[IN:R ] X",
        ):
            with self.assertRaises(ValueError):
                trees.parse(bad)

    def test_disjoint_alignment(self):
        t = trees.parse("[IN:R [SL:A B ] [SL:C B ] ]")
        self.assertEqual(list(trees.arrangements(("b",), t)), [])
        self.assertEqual(len(list(trees.arrangements(("b", "b"), t))), 2)
        outer = trees.node("Q", [trees.nested("Y", t)])
        cnt = Counter()
        marks = [(0, 1, "Y"), (1, 3, "Y")]
        self.assertEqual(
            trees.assign(("a", "b", "b"), marks, outer, cnt), [(0, 1, "Y", ()), (1, 3, "Y", t)]
        )
        self.assertFalse(cnt)

    def test_exact_fragment_count(self):
        # One mask per ordered subsequence. Count starts of selected runs.
        samples = [v for n in range(6) for v in product("ab", repeat=n)]
        for source in samples:
            costs = {}
            for mask in product((False, True), repeat=len(source)):
                dest = tuple(x for x, m in zip(source, mask, strict=True) if m)
                runs = sum(1 for i, m in enumerate(mask) if m and (not i or not mask[i - 1]))
                costs[dest] = min(runs, costs.get(dest, runs))
            for dest in samples:
                self.assertEqual(limits.pieces(source, dest), costs.get(dest))

    def test_join_chain_and_strict_threshold(self):
        q = parse_text("A x B y C")
        marks = [(i, i + 1, r) for i, r in enumerate("ABABA")]
        self.assertEqual(list(joining.adjacent(marks)), [(0, 2), (1, 3), (2, 4)])
        states, layout = joining.apply([q], [(0, marks)], ["I"], [1, 0, 2], 0)
        self.assertEqual(layout, [[[0, 2, 4], [1], [3]]])
        self.assertEqual(states[0][1][0], ("I", "A", ("a", "b", "c")))
        self.assertEqual(joining.groups(marks, [False, True, True]), [[0], [1, 3], [2, 4]])
        with self.assertRaises(ValueError):
            joining.groups(marks, [True])

    def test_recursion_stops_on_identical_input(self):
        key = ("X", "R", ("a",))
        reader = Reader.__new__(Reader)
        reader.levels = 3
        reader.votes = {key: ("X", 0.25)}
        reader.parts = {("X", ("a",)): [key]}
        state = [("X", [key])]
        self.assertEqual(trees.depth(reader.decode(state, 0)[0]), 4)
        self.assertEqual(trees.depth(reader.decode(state, 0.25)[0]), 1)

    def test_public_positions(self):
        q = parse_text("Gra\u0308ser   und Öl")
        item = dict(role="W", text="Gräser Öl", pieces=ask.pieces(q, [0, 2]))
        row = dict(intent="Q", arguments=[item])
        self.assertEqual(ask.canonical(q, row), trees.parse("[IN:Q [SL:W Gräser Öl ] ]"))
        item["pieces"][0]["end"] -= 1
        with self.assertRaises(ValueError):
            ask.canonical(q, row)

    def test_index_preserves_row_order(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute(
            "CREATE TABLE contacts (reader,feature,position,weights,PRIMARY KEY(reader,feature))"
        )
        vocab = [str(n) for n in range(530, 0, -1)]
        rows = [[[i, 0.5]] for i in range(len(vocab))]
        net = dict(mode="D", vocabulary=vocab, state=dict(outputs=530, rows=rows))
        config = dict(nets={"k": pack.insert(db, "k", net)})
        self.assertEqual(index.subset(db, config, "k", set(vocab) | {"missing"}), net)


@unittest.skipUnless(os.getenv("NERVA_SEGMENT_CLI"), "requires trained application")
class Local(unittest.TestCase):
    def run_cli(self, *args, ok=True):
        p = subprocess.run(
            [os.environ["NERVA_SEGMENT_CLI"], *args], capture_output=True, text=True, timeout=60
        )
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        self.assertEqual(p.returncode, 2)
        self.assertNotIn("Traceback", p.stderr)

    def test_concurrent_parts(self):
        text = "Erinnere mich daran, Oma morgen anzurufen"
        row = self.run_cli("--json", "--erklaeren", text)
        ask.canonical(parse_text(text), row)
        args = {a["role"]: a for a in row["arguments"]}
        self.assertEqual(row["intent"], "CREATE_REMINDER")
        self.assertEqual(row["decision"]["joined"], 1)
        self.assertEqual([x["text"] for x in args["TODO"]["pieces"]], ["Oma", "anzurufen"])
        self.assertEqual(args["DATE_TIME"]["text"], "morgen")
        call = args["TODO"]["request"]
        self.assertEqual(call["intent"], "CREATE_CALL")
        self.assertEqual(call["arguments"][0]["request"]["intent"], "GET_CONTACT")

    def test_other_model(self):
        row = self.run_cli("--massive", "--json", "Spiele Musik von Adele")
        self.assertNotIn("decision", row)
        self.assertEqual(row["intent"], "play_music")
        self.assertEqual([a["text"] for a in row["arguments"]], ["Adele"])

    def test_rejection(self):
        self.run_cli("!", ok=False)
        self.run_cli("--massive", "--tokenisiert", "Hallo", ok=False)
        self.run_cli("ja " * 257, ok=False)


if __name__ == "__main__":
    unittest.main()
