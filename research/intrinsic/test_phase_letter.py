"""Synthetic controls for H133. No experiment archive is read."""
from copy import deepcopy
from unittest import TestCase

import numpy as np

from .phase_letter import CELL, contrast, substitute, trace


class Letter(TestCase):
    def test_only_second_cell_changes(self):
        image = np.zeros((800, 1280, 3), np.uint8)
        image[264:283, 401:411] = 51
        image[264, 390:392] = 20
        image[282, 400] = 10
        patch = np.zeros_like(image[CELL])
        patch[0, 1] = 20
        changed, count = substitute(image, patch)
        self.assertEqual(count, 3)
        self.assertTrue(np.all(image[264, 391] == 20))
        changed[CELL] = image[CELL]
        np.testing.assert_array_equal(changed, image)
        with self.assertRaises(ValueError):
            substitute(image, image[CELL])
        image[264, 401] = 0
        with self.assertRaises(ValueError):
            substitute(image, patch)

    def test_single_delayed_receptor_event_can_leave_choice_silent(self):
        bins = [dict(copy=[False]*29, motor=[0]*29, motor_arrivals=[0]*29,
                     current=[0]*29, signature=[0]*8, core=[0]*8, planes=[0, 0, 0])
                for _ in range(32)]
        a = dict(start=1, end=320000, bins=bins, keys=[], motor=[0]*29,
                 visual_trace=[[] for _ in bins])
        b = deepcopy(a)
        for net, tick in ((a, 0), (b, 31)):
            net["visual_trace"][tick] = [[8192, 1]]
            net["bins"][tick]["planes"][2] = 1
        b["bins"][3]["motor_arrivals"][0] = 1
        hz = np.zeros((3, 4096))
        other = hz.copy()
        other[2, 0] = 0.125
        diff = contrast(a, b, hz, other)
        self.assertIsNone(diff["choice"])
        self.assertIsNone(diff["first_tick"]["motor"])
        self.assertEqual(diff["first_tick"]["receptor"], 1)
        self.assertEqual(diff["first_tick"]["motor_arrivals"], 4)
        self.assertEqual(diff["changed_rates"], [0, 0, 1])
        self.assertEqual(diff["abs_spikes"], [0, 0, 2])
        b["visual_trace"][31].append([8192, 1])
        with self.assertRaises(ValueError):
            trace(b)
