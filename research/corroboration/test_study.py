"""Protocol controls with optional native runs via NERVA_LAB."""

import itertools
from math import comb
import os
from pathlib import Path
import random
import unittest
from unittest.mock import Mock

import numpy as np

from capability_lab.choice import call, exceptions, collect
from . import active, cost, dialogue, drift, field, judge, pairs, panel, replay, synapses, writeback
from . import ceiling, rectangles, pressure, verify_ceiling


class Design(unittest.TestCase):
    def test_all_binary_two_by_two_tables_and_masks(self):
        grids = [np.array(x).reshape(2, 2) for x in itertools.product(range(2), repeat=4)]
        for grid in grids:
            bits = {16 * i + j: int(grid[i, j]) for i, j in itertools.product(range(2), repeat=2)}
            forbidden = list(rectangles.rectangles(bits))
            self.assertEqual(
                len(forbidden), int(grid[0, 0] == grid[1, 1] != grid[0, 1] == grid[1, 0])
            )
            for entries in grids:
                mask = entries.astype(bool)
                expected = int(mask.sum()) - int(bool(forbidden) and mask.all())
                self.assertEqual(ceiling.optimal(grid, mask)["hits"], expected)

    def test_chain_verifier(self):
        paths = verify_ceiling.chains()
        self.assertEqual(paths.shape, (40320, 9))
        self.assertEqual(verify_ceiling.minimum_error([1, 2], [3, 3], paths), 1)
        self.assertEqual(verify_ceiling.minimum_error([1, 2], [3, 2], paths), 0)

    def test_balanced_future_instruction(self):
        for seed in pressure.SEEDS:
            order, lessons = pressure.curriculum(seed)
            y = pressure.labels(seed, "rule")
            self.assertEqual(len(set(order)), 128)
            self.assertEqual(sum(y[k] != b for k, (_, b) in zip(order, lessons, strict=True)), 64)

    def test_components_across_roles(self):
        rows = [
            pairs.Pair("a", "Hallo, Welt!", "Z"),
            pairs.Pair("b", "x", "hallo_welt"),
            pairs.Pair("c", "X", "y"),
            pairs.Pair("e", "A", "B"),
        ]
        assignment = pairs.groups(rows)
        self.assertEqual(assignment, {"a": "a", "b": "a", "c": "a", "e": "e"})
        self.assertEqual(assignment, pairs.groups(rows[::-1]))

    def test_peers_ignore_their_own_vote(self):
        for other in range(10):
            for bit in (0, 1):
                p = panel.peers([[0, bit]] + [[j, int(j <= other)] for j in range(1, 10)])
                self.assertEqual(p[0], [[[0, bit]], int(other >= 5)])

    def test_opposite_worlds_preserve_earlier_observations(self):
        for seed in active.SEEDS:
            a, b = [active.target(seed, side) for side in (0, 1)]
            disputed = set(exceptions(seed))
            self.assertEqual({i for i in range(256) if a[0][i] != b[0][i]}, disputed)
            self.assertEqual(len(set(a[1]) & set(b[1])), 0)
            queries = {k: [0, 1] for k in disputed}
            self.assertEqual(*[active.observe(seed, side, queries, "echo") for side in (0, 1)])

    def test_uniform_expectation(self):
        for n in range(3, 8):
            for k in range(n + 1):
                for y in (0, 1):
                    pool = [1] * k + [0] * (n - k)
                    p, q = cost.uniform(n, k, y)
                    orders = list(itertools.permutations(pool, 3))
                    self.assertEqual(len(orders), 6 * comb(n, 3))
                    self.assertAlmostEqual(p, sum((sum(a) >= 2) == y for a in orders) / len(orders))
                    self.assertAlmostEqual(q, 2 + sum(a != b for a, b, _ in orders) / len(orders))

    def test_mirror_without_confirmation(self):
        x = [[[0, 1], None], [[1, 1], 0]]
        self.assertEqual(replay.twice(x, "opposite"), [x[0], x[0], x[1], [[0, 0], 1]])

    def test_coding(self):
        self.assertEqual(field.channel([1.0, 0.0, 0.0]), [[18, 1]])
        self.assertEqual(field.channel([0.0, 0.0, 1.0]), [[1, 0]])
        with self.assertRaises(ValueError):
            field.channel([0.9, 0.2, -0.1])

    def test_no_false_independence_or_empty_input(self):
        records = [
            ("A", "Ein Satz"),
            ("Kopie", "Ein  Satz"),
            ("a", " Ein Satz "),
            ("B", "Zwei Sätze"),
        ]
        self.assertEqual(list(judge.distinct(records)), [records[0], records[-1]])
        with self.assertRaises(ValueError):
            list(judge.distinct([("A", "X"), ("a", "Y")]))
        with self.assertRaises(ValueError):
            judge.clean("  ")
        result = judge.judge(None, records[:3], lambda s: dict(stimme=1))
        self.assertEqual((result["urteil"], result["kopien"]), ("offen", 2))


@unittest.skipUnless(os.environ.get("NERVA_LAB"), "set NERVA_LAB for Rust")
class Native(unittest.TestCase):
    def setUp(self):
        self.bin = Path(os.environ["NERVA_LAB"])
        self.weights = [[0.1, 0.9], [0.9, 0.1], [0.8, 0.2], [0.2, 0.8], [0.6, 0.4], [0.4, 0.6]]

    def test_observe_only_on_conflict(self):
        for a, b, c in itertools.product(range(2), repeat=3):
            values = [a ^ 1, b, c]
            seen = []

            def fetch(k, j):
                seen.append(j)
                return values[j]

            pred = panel.dialogue(self.bin, ["x"], {"x": [1, 2, 0]}, self.weights, fetch)
            self.assertEqual(pred["x"]["bit"], int(a + b + c >= 2))
            self.assertEqual(seen, [0, 1, 2] if a != b else [0, 1])

    def test_text_first(self):
        for a, b, c in itertools.product(range(2), repeat=3):
            values = [b ^ 1, c]
            result, log = dialogue.consult(
                self.bin, ["x"], {"x": [1, 0]}, self.weights, {"x": a}, lambda k, j: values[j]
            )
            self.assertEqual(log["x"], [0] if a == b else [0, 1])
            self.assertEqual(result["x"]["bit"], int(a + b + c >= 2))

    def test_no_teaching_access_to_unrequested_items(self):
        mask = [False, True, False]
        read = []

        def fetch(i, j):
            read.append([i, j])
            return int(j != 0)

        plan = writeback.observations(
            self.bin, mask, [0, 0, 0], self.weights + [[0.5, 0.5]] * 10, fetch, random.Random(1)
        )
        self.assertEqual(read, [[1, 0], [1, 1]])
        self.assertEqual(len(plan["review"]), 1)

    def test_no_evidence_from_copies(self):
        single = [[[[0, 0]], 1]]
        triple = [[[[0, 0]] * 3, 1]]
        a, b = synapses.learn(self.bin, [(1, single), (1, triple)])
        self.assertEqual(a, b)
        (result,) = synapses.probe(self.bin, [(a["weights"], [single[0][0], triple[0][0]])])
        self.assertEqual(*result["volts"])

    def test_timelines(self):
        events, _, _ = drift.world(12507, "sparse")
        modes = drift.MODES
        data = call(
            self.bin, "corroboration", [dict(op="stream", memory=m, events=events) for m in modes]
        )
        for r, m in zip(data, modes, strict=True):
            drift.audit(r, m, events)
            r["volts"][0][0][0] = 1.0
            with self.assertRaises(ValueError):
                drift.audit(r, m, events)

    def test_source_free_recall(self):
        s = 12601
        original = collect(self.bin, [s])
        (mask,) = active.ask(self.bin, original, [s])
        (state,) = synapses.learn(self.bin, [(8, active.phase(s)[1])])
        data = writeback.loop(self.bin, s, original[str(s)], mask, state)
        writeback.statistics(s, data)
        for arm in data["arms"][:2]:
            self.assertEqual(arm["motor"][0], data["arms"][2]["motor"][0])
            expected = list(map(int, writeback.selection(arm["motor"][0])))
            for index, bit in arm["plan"]["decisions"]:
                expected[index] = bit
            self.assertEqual(list(map(int, writeback.selection(arm["motor"][1]))), expected)

    def test_read_until_decided(self):
        for bits, verdict, used in [
            ([None, 1, 0], "offen", 3),
            ([None, 1, 1, 0], "gestützt", 3),
            ([1, 0, None, 0, 1], "widersprochen", 4),
            ([0, 1, 1, 0], "gestützt", 3),
        ]:
            inspected = Mock(side_effect=[dict(stimme=x) for x in bits])
            rows = [(str(i), str(i)) for i in range(len(bits))]
            output = judge.judge(self.bin, rows, inspected)
            self.assertEqual((output["urteil"], inspected.call_count), (verdict, used))

    def test_no_contradiction_from_neutral_reader(self):
        model = Mock()
        w = [[0.75, 0.25]] * 40
        for prob, vote in [
            ([0.2, 0.65, 0.15], None),
            ([0.9, 0.05, 0.05], None),
            ([0.1, 0.05, 0.85], 0),
            ([0.5, 0.5, 0], None),
        ]:
            model.predict.return_value = [prob]
            out = judge.evidence(self.bin, model, w, "a", "b")
            self.assertEqual(out["stimme"], vote)


if __name__ == "__main__":
    unittest.main()
