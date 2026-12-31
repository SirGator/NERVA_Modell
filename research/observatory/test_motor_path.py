"""Small independent checks on the desktop projection and common-support estimator."""

import unittest
from copy import deepcopy

from . import motor_path as study


class Projection(unittest.TestCase):
    def setUp(self):
        edges = [[2048 + i * 7, 256 + i, 512 + i, 1.0, 1000] for i in range(105)]
        self.headers = []
        for stride in (2, 3):
            for shift in range(stride):
                self.headers.append(
                    {
                        "cells": [[i, 0, 0, 0, 0, False] for i in range(722)],
                        "groups": [0] * 9 + [105],
                        "keys": list(range(105)),
                        "initial": {"edges": edges[shift::stride], "routes": [[0]] * 9 + [[105]]},
                    }
                )

    def test_partial_headers_require_all_endpoints(self):
        self.assertEqual(len(study.project(self.headers)), 105)
        with self.assertRaises(ValueError):
            study.project(self.headers[:1])
        for column, changed in ((1, 257), (2, 513), (4, 500)):
            headers = deepcopy(self.headers)
            headers[0]["initial"]["edges"][0][column] = changed
            with self.assertRaises(ValueError):
                study.project(headers)

    def test_weight_changes_do_not_rewire_contacts(self):
        self.headers[0]["initial"]["edges"][0][3] = 0.1
        self.assertEqual(len(study.project(self.headers)), 105)
        self.headers[0]["cells"][256][5] = True
        with self.assertRaises(ValueError):
            study.project(self.headers)

    def test_partial_snapshot_cannot_change_endpoint_or_count(self):
        edges = study.project(self.headers)
        snapshot = self.headers[0]["initial"]
        study.check_snapshot(edges, snapshot)
        snapshot["routes"][9][0] -= 1
        with self.assertRaises(ValueError):
            study.check_snapshot(edges, snapshot)
        snapshot["routes"][9][0] += 1
        snapshot["edges"][0][2] = 511
        with self.assertRaises(ValueError):
            study.check_snapshot(edges, snapshot)

    def test_time_boundaries_and_distinct_sources(self):
        events = [[49000, 261], [49001, 261], [50000, 270], [50000, 512], [49999, 513]]
        core, direct, active, late, motor, pending = study.tally(events, 50000, {261})
        self.assertEqual((core, direct, active, late), (3, 2, 1, 1))
        self.assertEqual(motor, {1: 1})
        self.assertEqual(pending, {0: 1})
        with self.assertRaises(ValueError):
            study.tally([[0, 260]], 50000, {261})


class Matching(unittest.TestCase):
    def test_nonoverlap_is_explicit(self):
        a, b = {"phase": 0, "core": 80}, {"phase": 1, "core": 80}
        self.assertEqual(study.matched([a], [b]), {"weight": 0})
        self.assertEqual(study.matched([a], [a | {"core": 81}]), {"weight": 0})

    def test_full_stratum_means_and_common_weights(self):
        a = {"phase": 0, "core": 80, "silent": 0}
        b = a | {"core": 81}
        early = [a, a | {"silent": 1}, b, b]
        late = [a, b, b, b]
        m = study.matched(early, late)
        self.assertEqual(m["weight"], 3)
        self.assertEqual(m["early"]["core"], m["late"]["core"])
        self.assertAlmostEqual(m["early"]["silent"], 1 / 6)
        self.assertEqual(m["late"]["silent"], 0)


if __name__ == "__main__":
    unittest.main()
