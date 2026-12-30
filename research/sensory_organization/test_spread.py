from copy import deepcopy
from unittest import TestCase

import numpy as np

from .audit_foreground import Replay
from .once import SINGLE
from .spread import ARMS, designs, paired, recurrent
from .triples import SIGNS, SUBSETS, held_out


def grid(strength=0.049, probe=0.0, delay=30):
    ids = [1280 * y + x for y in range(7) for x in range(7)]
    edges = 4 * 6 * 7 + 4 * 6 * 6
    result = {
        "pixels": ids,
        "cells": 8 * 49 + 4,
        "contacts": 16 * 49 + 6 * edges + 2,
        "recurrent_contacts": 2 * edges,
    }
    return Replay(result, recurrent("imc", strength, probe, delay)["settings"])


class Spread(TestCase):
    def test_single_exposure_retains_the_other_eight_signs(self):
        plan = designs(SIGNS, SINGLE)
        self.assertEqual(len(plan), 9 * 12)
        for s in plan.values():
            other = held_out(s, SIGNS)
            self.assertEqual(len(other), 8)
            self.assertNotIn(s["letters"], other)
            with self.assertRaises(ValueError):
                held_out(s)

    def test_only_the_contacts_active_in_the_relevant_phase_differ(self):
        plan = designs()
        self.assertEqual(len(plan), len(SUBSETS) * 6)
        for q in SUBSETS:
            fields = {}
            for k in ARMS:
                s = deepcopy(plan[k + "-" + q])
                c = s["settings"].pop("spread")
                self.assertEqual((c["strength"], c["probe"], c["delay"]), ARMS[k])
                fields[k] = s
            self.assertTrue(all(f == fields["cut"] for f in fields.values()))
            self.assertEqual(fields["cut"]["letters"], q)

    def test_two_hops_need_neighbors_with_the_same_sign_and_an_early_arrival(self):
        net = grid()
        # All nine predictors in the central square are initially silent.
        pixels = np.arange(49).reshape(7, 7)
        ring = pixels[2:5, 2:5].ravel()
        net.w[:, 0] = 0.3
        net.w[ring, 0] = 0.0001
        quiet = np.zeros_like(net.w, dtype=bool)
        times, copies = net.propagate(21, quiet, True)
        self.assertEqual([times[i, 0] for i in ring], [131, 161, 131, 161, 161, 161, 131, 161, 131])
        self.assertTrue((copies[:, 0] == 201).all())
        self.assertFalse(times[:, 1].any())
        for cue, learning in ((0, True), (21, False)):
            times, copies = net.propagate(cue, quiet, learning)
            self.assertFalse(times[ring].any())
            self.assertFalse(copies[ring].any())
        late = grid(delay=1200)
        late.w = net.w.copy()
        times, copies = late.propagate(21, quiet, True)
        # The three early and two late arrivals no longer sum to threshold
        # at the middle of each side. The four corners can still drive the center.
        self.assertEqual(times[ring, 0].tolist(), [1301, 0, 1301, 0, 2501, 0, 1301, 0, 1301])
        self.assertFalse(copies[ring].any())

    def test_a_change_at_recall_cannot_change_training(self):
        panel = {
            a: {
                "weights": [0.2],
                "exposure": [1],
                "pixels": [2],
                "contacts": 7,
                "recurrent_contacts": 2,
            }
            for a in (*ARMS, "wide")
        }
        paired(panel)
        for arm, key in (
            ("fast", "weights"),
            ("cut", "exposure"),
            ("slow", "weights"),
            ("wide", "pixels"),
            ("cut", "contacts"),
        ):
            invalid = deepcopy(panel)
            invalid[arm][key] = 23
            with self.assertRaises(ValueError):
                paired(invalid)
