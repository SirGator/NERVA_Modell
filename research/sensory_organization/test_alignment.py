from collections import Counter
from itertools import product
from unittest import TestCase

import numpy as np

from .alignment import LETTERS, LOCAL, config, job, panel, shift, source_index
from .audit_alignment import Spatial
from .foreground import VIEWS, raw


class Alignment(TestCase):
    def test_completeness_and_unique_inverse(self):
        actual = Counter(panel())
        self.assertEqual(len(actual), 192)
        self.assertEqual(set(actual.values()), {1})
        for k, (x, y) in product(LETTERS, LOCAL):
            self.assertEqual(actual["near" if x or y else "central", k, x, y], 1)
            self.assertEqual(actual["still", k, x, y], 1)
        self.assertEqual(
            [source_index(x, y) for y, x in product((1, 0, -1), repeat=2)], list(range(9))
        )
        with self.assertRaises(ValueError):
            source_index(0, 2)

    def test_no_displacement_information_or_targets_cross_the_graph_boundary(self):
        req = job(0, config())
        self.assertEqual(set(req), {"width", "height", "settings", "tests", "exposure"})
        self.assertEqual(req["exposure"], [raw("stimuli")[VIEWS[0], "h"]])
        self.assertEqual(req["tests"][0], req["tests"][-1])
        self.assertTrue(
            all(len(item) == 2 and len(item[1]) == 3 for frame in req["tests"] for item in frame)
        )
        for i, x, y in [(0, -1, 0), (1279, 1, 0), (11, 0, -1), (1280 * 799, 0, 1)]:
            with self.assertRaises(ValueError):
                shift([[i, [1] * 3]], x, y)

    def test_a_real_tie_and_an_out_of_range_change_both_leave_the_source_untouched(self):
        n = 25
        count = 4 * 4 * 5 + 4 * 4 * 4
        field = {
            "pixels": [x + 1280 * y for y, x in product(range(5), repeat=2)],
            "contacts": 126 * n + 12 * count + 38,
            "cells": 64 * n + 23,
            "recurrent_contacts": 2 * count,
        }
        net = Spatial(field, config()["settings"])

        def project(sites):
            pulses = np.zeros((n, 2), dtype=bool)
            pulses[12, 0] = True
            copies = np.zeros((n, 2), dtype=np.int64)
            copies[sites, 0] = 201
            cells = np.zeros(net.size, dtype=np.int64)
            cells[0] = 21
            return net.project(cells, pulses, copies)

        self.assertFalse(project([11, 13]).any())
        self.assertTrue(net.conflict)
        self.assertFalse(project([10]).any())
        self.assertFalse(net.conflict)
        self.assertTrue(project([11])[12, 0])
        self.assertEqual(net.choice, [3])
