from copy import deepcopy
from unittest import TestCase

from .graph_audit import audit
from .inputs import BASE
from .survey import basic, cases, topologies
from .trials import read


class ExportedDesigns(TestCase):
    def test_graph_records(self):
        graphs = read(BASE / "results" / "survey-graphs.json.gz")
        self.assertEqual(len(basic()), 25)
        self.assertEqual(len(topologies()), 61)
        self.assertEqual(len(cases()), 264)
        for group in graphs.values():
            self.assertEqual(set(group), set(topologies()))
            for field in ("sensory", "motor", "signs"):
                self.assertEqual(len({d[field] for d in group.values()}), 1)
            for name, layout in basic().items():
                h = layout["parts"]
                b = layout["bridges"]
                row = group[name]
                self.assertEqual(row["cross"], b * 480)
                self.assertEqual(row["reachable"], h * h if b else h)
                if h > 1:
                    self.assertEqual(group[f"label{h}"]["graph"], group["h1b0"]["graph"])
                    self.assertNotEqual(row["graph"], group[f"label{h}"]["graph"])
                self.assertEqual(row["proposals"], 8 * (12 - b) * 480)
                self.assertTrue(0 < row["accepted"] < row["proposals"])

    def test_rejects_graph_errors(self):
        # A regular four-way ring with the same exact sign at each recurrent slot.
        rows = [
            [(i // 120) * 120 + (i + j + 5) % 120 for j in range(9)]
            + [((i // 120 - 1) % 4) * 120 + (i + j) % 120 for j in range(9, 12)]
            for i in range(480)
        ]
        correct = {
            "internal": rows,
            "afferents": [list(range(i * 8, (i + 1) * 8)) for i in range(16)] * 30,
            "motor_inputs": [list(range(i * 60, (i + 1) * 60)) for i in range(8)] * 4,
            "layout": {"parts": 4, "bridges": 3, "route": "ring"},
            "trades": {"proposed": 0, "accepted": 0},
            "cells": 640,
            "contacts": 11520,
        }
        self.assertEqual(audit(correct)["reachable"], 16)
        for k, bad in [
            ("contacts", 11519),
            ("cells", 641),
            ("internal", rows[:-1]),
            ("layout", {"parts": 4, "bridges": 3, "route": "pairs"}),
        ]:
            with self.assertRaises(ValueError):
                audit(correct | {k: bad})
        for name in ("motor_inputs", "internal", "afferents"):
            wrong = deepcopy(correct)
            wrong[name][0][0] = wrong[name][0][1]
            with self.assertRaises(ValueError):
                audit(wrong)
