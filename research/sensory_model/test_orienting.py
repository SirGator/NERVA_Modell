"""Paired counterfactuals in the timing region and its independent reconstruction."""

from unittest import TestCase

import numpy as np

from sensory_organization.audit_temporal import panel
from sensory_organization.temporal import mask

from .audit_orienting import schedule
from .audit_window_confirmation import paired
from .clock_replay import front
from .onset_replay import Tissue, connections
from .orienting import MODES, PANEL, region, request
from .window import WINDOW, designs
from .window_confirmation import comparisons
from .window_confirmation import designs as randomized


class Orientation(TestCase):
    def test_fragment_times_are_independent_of_the_required_decision(self):
        seed = 30969
        spec = randomized()["joint"]
        tasks = list(panel(seed, True))
        tests = request(seed, 0, spec)["probes"]
        self.assertEqual(tests, request(seed, 1, spec)["probes"])
        for i, k in enumerate(PANEL):
            epochs = []
            for j, key in enumerate(spec["modes"][1:], 1):
                stimulus = tests[i + len(PANEL) * j]
                events = {1: mask(stimulus["cue"])} | {
                    f["at"] + 1: mask(f["cue"]) for f in stimulus["frames"]
                }
                self.assertEqual(events, schedule(seed, k, key, tasks[k][0]))
                at = sorted(events)
                self.assertIn(at[1], range(1201, 2202))
                self.assertIn(at[2] - at[1], range(150, 231))
                self.assertIn(at[3] - at[1], range(320, 441))
                counts = [events[t].bit_count() for t in at[1:4]]
                self.assertEqual(sum(counts), 24)
                self.assertIn(counts[0], range(9, 12))
                self.assertIn(counts[1], range(8, 10))
                if key == "overload":
                    self.assertEqual(events[1].bit_count(), 13)
                else:
                    self.assertLessEqual(events[1].bit_count(), 12)
                    _, released = front(events, WINDOW)
                    self.assertEqual(
                        released,
                        {
                            at[2] + dt: b
                            for dt, b in zip((600, 3000, 4200), tasks[k][0], strict=True)
                            if b
                        },
                    )
                epochs.append(stimulus["frames"])
            self.assertEqual(epochs[0], epochs[2])

    def test_paired_margin_is_strict(self):
        starts = {
            n: {
                k: {"edge": {"identical": 1 if k == "joint" else (234 - n % 2) / 312}}
                for k in randomized()
            }
            for n in range(24)
        }
        x = {"starts": starts, "comparisons": comparisons(starts)}
        paired(x)
        self.assertEqual(x["comparisons"]["trigger"]["above_margin"], 12)
        x["comparisons"]["recovery"]["above_margin"] = 24
        with self.assertRaises(ValueError):
            paired(x)

    def test_equal_fan_in_fan_out_and_exposure(self):
        for h in (1, 2, 3, 4, 6, 8, 16):
            for shape in ("mixed", "layers", "clusters"):
                spec = region(h, shape=shape)["config"]["clock"]["onset"]
                m = connections(30960, spec)
                np.testing.assert_array_equal(np.bincount(m[:, :8].ravel()), np.full(128, 24))
                inner = m[:, 8:] - 128
                np.testing.assert_array_equal(np.bincount(inner.ravel()), np.full(384, 8))
                distinct = (inner // (384 // h)) != (np.arange(384) // (384 // h))[:, None]
                self.assertTrue((distinct.sum(axis=1) == spec["bridges"]).all())
                self.assertTrue(all(len(set(row)) == 16 for row in m))
                self.assertFalse((inner == np.arange(384)[:, None]).any())

    def test_frozen_probe_has_the_same_dynamics_but_cannot_update_a_single_contact(self):
        cfg = region(4, drive=0.90, recurrent=0.04)["config"]
        a = Tissue(30960, cfg)
        first = a.w.copy()
        q = {1: (1 << 24) - 1}
        trial, zero = a(q)
        self.assertEqual(zero, [0, 0])
        np.testing.assert_array_equal(first, a.w)
        practice, count = a(q, practice=True)
        self.assertEqual(trial, practice)
        self.assertTrue(all(x > 0 for x in count))
        self.assertEqual(np.count_nonzero(a.w != first), sum(count))
        with self.assertRaises(ValueError):
            front(q, cfg["clock"])
        with self.assertRaises(ValueError):
            front(q, WINDOW, trial)

    def test_precursor_can_be_stronger_than_the_first_question_fragment(self):
        spec = designs()["joint"]
        seed = 30960
        probes = request(seed, 0, spec)["probes"]
        tasks = list(panel(seed, True))
        for j, key in enumerate(MODES):
            for offset, i in enumerate(PANEL):
                z = probes[j * 156 + offset]
                inputs = ({1: mask(z["cue"])} if z["cue"] else {}) | {
                    f["at"] + 1: mask(f["cue"]) for f in z["frames"]
                }
                self.assertEqual(inputs, schedule(seed, i, key, tasks[i][0]))
                if j >= 2:
                    self.assertEqual(inputs[1].bit_count(), 12)
                    self.assertEqual(inputs[1601].bit_count(), 10)
                _, out = front(inputs, WINDOW)
                wanted = {
                    t + (1800 if j else 0): b
                    for t, b in zip((601, 3001, 4201), tasks[i][0], strict=True)
                    if b
                }
                self.assertEqual(out, wanted)
