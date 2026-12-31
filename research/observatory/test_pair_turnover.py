"""Directed pairs are identities of endpoints, independent of edge IDs."""

import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import journal
from . import pair_turnover as turnover


class PairTests(TestCase):
    def test_return_intervals_and_birth_concentration(self):
        pairs = turnover.Pairs({1: (256, 257)})
        pairs.update(1, [], [1])
        events = pairs.update(21, [[2, 256, 257], [3, 257, 256]], [])
        pairs.update(22, [], [2])
        events += pairs.update(122, [[4, 256, 257]], [])
        pairs.update(123, [], [4])
        events += pairs.update(224, [[5, 256, 257]], [])
        summary = turnover.summary(events)
        self.assertEqual(summary["distinct_pairs"], 2)
        self.assertEqual(summary["returning"], 3)
        self.assertEqual(summary["repeat_births_in_segment"], 2)
        self.assertEqual(summary["fraction_within_1s"], 0.25)
        self.assertEqual(summary["fraction_within_5s"], 0.5)
        self.assertEqual(summary["effective_pairs"], 1.6)
        self.assertEqual(summary["max_for_one_pair"], 3)
        self.assertIsNone(turnover.summary([])["return_fraction"])

    def test_no_parallel_edges_or_recycled_identifiers(self):
        initial = {1: (256, 257)}
        with self.assertRaisesRegex(ValueError, "parallel"):
            turnover.Pairs({**initial, 2: (256, 257)})
        for births, prunes in [
            ([[2, 256, 257]], []),
            ([[2, 256, 257]], [1]),
            ([[2, 257, 256], [3, 257, 256]], []),
            ([[1, 257, 256]], []),
            ([[2, 256, 256]], []),
            ([], [42]),
        ]:
            with self.subTest(births=births, prunes=prunes), self.assertRaises(ValueError):
                turnover.Pairs(initial).update(20, births, prunes)
        pairs = turnover.Pairs(initial)
        pairs.update(1, [], [1])
        with self.assertRaises(ValueError):
            pairs.update(2, [[1, 256, 257]], [])

    def test_snapshot_checks_sample_and_aggregate(self):
        pairs = turnover.Pairs({12: (256, 257)})
        graph = {"routes": [[0]] * 121, "synapses": turnover.FIXED + 1, "edges": [[12, 256, 257]]}
        graph["routes"][12] = [1]
        pairs.check(graph, {256: 1, 257: 1})
        with self.assertRaisesRegex(ValueError, "directed route"):
            pairs.check(graph, {256: 1, 257: 2})
        graph["edges"][0] = [12, 257, 256]
        with self.assertRaisesRegex(ValueError, "sampled"):
            pairs.check(graph, {256: 1, 257: 1})
        graph["routes"][12] = [0]
        with self.assertRaisesRegex(ValueError, "inventory"):
            pairs.check(graph, {256: 1, 257: 1})

    def test_routes_use_recorded_membership_and_keep_direction(self):
        data = turnover.routes(
            [[257, 259], [256, 258]],
            [(257, 259)],
            [(256, 259)],
            [((256, 259), 22), ((259, 258), None)],
        )
        self.assertEqual(data["start"], [[1, 0], [0, 0]])
        self.assertEqual(data["births"], [[0, 1], [1, 0]])
        self.assertEqual(data["returning"], [[0, 0], [1, 0]])
        self.assertEqual(data["end"], data["returning"])

    def test_preview_ignores_incomplete_tail_and_rejects_short_prefix(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "windows").mkdir()
            parts = [[256], [257]]
            header = {
                "hemispheres": {"parts": parts},
                "window_us": turnover.WINDOW_US,
                "cells": [[256, 1], [257, 2]],
                "initial": {"synapses": turnover.FIXED, "routes": [[0]] * 121, "edges": []},
            }
            journal.store(root / "header.json.gz", header)
            journal.store(root / "windows/0.json.gz", {"growth": [[7, 257, 256]], "pruned": []})
            row = {
                "i": 0,
                "start": 1,
                "end": 50000,
                "identical": True,
                "synapses": turnover.FIXED + 1,
                "formed": 1,
                "removed": 0,
                "structure": False,
            }
            line = (json.dumps(row) + "\n").encode()
            (root / "journal.jsonl").write_bytes(line + b'{"unfinished":')
            with self.assertRaisesRegex(ValueError, "membership"):
                turnover.extract(root, {}, turnover.Pairs({}), 0, parts[::-1], preview=True)
            with patch.object(turnover, "PREVIEW", 1):
                out = turnover.extract(root, {}, turnover.Pairs({}), 0, parts, preview=True)
            self.assertEqual(out["prefix_sha256"], sha256(line).hexdigest())
            self.assertEqual(out["core_contacts"], 1)
            (root / "journal.jsonl").write_bytes(line)
            with self.assertRaisesRegex(ValueError, "insufficient"):
                turnover.extract(root, {}, turnover.Pairs({}), 0, parts, preview=True)
