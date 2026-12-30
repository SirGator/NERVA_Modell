"""Intervention scope, counterfactual motor labels and local budget invariants."""

from unittest import TestCase

import numpy as np

from sensory_organization.temporal import choose
from sensory_organization.trials import targets

from .audit_retention_confirmation import tests as verify_tests
from .budget_replay import FLOOR, project
from .retention import CAPS, condition, job, swapped, verify_caps
from .retention_confirmation import SEEDS, bits, designs, paired
from .transitions import history


class Intervention(TestCase):
    def test_recovery_requires_loss_of_the_same_case(self):
        masks = {0: {k: {"full": v} for k, v in zip("abc", (7, 9, 11), strict=True)}}
        self.assertEqual(
            history(masks, "full", "a", "b", "c"),
            {
                "acquired": 3,
                "lost": 2,
                "kept": 1,
                "new": 1,
                "recovered": 1,
                "still_correct": 1,
                "outside": 1,
            },
        )
        masks[0]["c"]["full"] = 1 << 18
        with self.assertRaises(ValueError):
            history(masks, "full", "a", "b", "c")

    def test_confirmatory_tests_count_whole_starts_and_two_gains_beat_ten_points(self):
        samples = {i: {k: {"full": 1} for k in designs()} for i in SEEDS}
        for i, s in enumerate(samples.values()):
            s["SSS-only-prediction"]["full"] = bits([True] * 3 + [False] * 15)
            s["SSS-only-gate"]["full"] = bits([True] * 2 + [False] * 16)
            if i % 2 == 0:
                s["SSSSSS-each"]["full"] = 7
        starts = {
            i: {k: {"joint": v["full"].bit_count() / 18} for k, v in s.items()}
            for i, s in samples.items()
        }
        measured = paired(starts)
        self.assertEqual(measured["recovery"]["above_margin"], 24)
        self.assertEqual(measured["location"]["above_margin"], 0)
        self.assertEqual(measured["preservation"]["above_margin"], 12)
        verify_tests({"comparisons": measured, "masks": samples})
        with self.assertRaises(ValueError):
            bits([True] * 17)

    def test_curriculum_controls_only_change_demonstration(self):
        for w in (0, 1):
            baseline, reverse, remap = (job(30670, w, condition(x)) for x in ("SSS", "SSN", "SSM"))
            ports = targets(30670, 0)
            for other in (reverse, remap):
                self.assertEqual(other["probes"], baseline["probes"])
                self.assertEqual(other["lessons"][:96], baseline["lessons"][:96])
            for a, b, c in zip(
                *(x["lessons"][96:] for x in (baseline, reverse, remap)), strict=True
            ):
                for key in ("cue", "frames"):
                    self.assertEqual(a[key], b[key])
                    self.assertEqual(a[key], c[key])
                self.assertNotEqual(a["effect"] is None, b["effect"] is None)
                k = a["effect"]
                self.assertEqual(c["effect"], None if k is None else ports[ports.index(k) ^ 1])

    def test_swapping_two_motor_pairs_twice_preserves_every_other_cell(self):
        bits = (1 << 7) | (1 << 586) | (1 << 674)
        seed = 30670
        for i, k in enumerate(targets(seed, 0)):
            example = [[bits | (3 << (608 + 8 * k))]]
            new = swapped(example, seed)
            self.assertEqual(new[0][0] & bits, bits)
            self.assertEqual(choose(new[0][0]), targets(seed, 3)[i])
            self.assertEqual(swapped(new, seed), example)

    def test_projection_scales_excess_locally_and_respects_the_floor(self):
        matrices = [np.full((128, 32), FLOOR, dtype=np.float32) for _ in range(3)]
        for w in matrices:
            w[0, 0] = 0.45
            w[1, 0] = 0.25
            w[0, 1] = 0.42
        original = matrices[0].copy()
        report = {
            "step": 48,
            "changed": 2,
            "cells": 32,
            "limited": 1,
            "removed": float(original[:, 0].sum(dtype=float) - 0.50),
        }
        project(matrices, {"motor": 0.50}, 48, report)
        for i in (0, 2):
            np.testing.assert_array_equal(original, matrices[i])
        np.testing.assert_array_equal(original[:, 1:], matrices[1][:, 1:])
        self.assertAlmostEqual(matrices[1][:, 0].sum(dtype=float), 0.50, places=6)
        ratio = (matrices[1][:2, 0] - FLOOR) / (original[:2, 0] - FLOOR)
        self.assertAlmostEqual(*ratio, places=6)
        self.assertTrue(np.all(matrices[1] >= FLOOR))
        published = [w.T.ravel().tolist() for w in matrices]
        verify_caps(published, CAPS)
        with self.assertRaises(ValueError):
            verify_caps(published, {"gate": 0.50})

    def test_a_retrieval_control_must_leave_the_lesson_schedule_and_topology_unchanged(self):
        base = job(1, 0, condition("SSS"))
        later = job(1, 0, condition("SSS", retrieval=CAPS))
        self.assertEqual(later, base | {"retrieval": CAPS})
        frozen = job(1, 0, condition("SSSS", frozen_after=96))
        self.assertEqual([x["frozen"] for x in frozen["lessons"]], [False] * 96 + [True] * 96)
        with self.assertRaises(ValueError):
            condition("SSQ")

    def test_question_contacts_compete_across_banks_only_with_the_same_source(self):
        w = [np.full((128, 32), FLOOR, dtype=np.float32) for _ in range(3)]
        w[0][0, 5] = 0.28
        w[2][0, 12] = 0.18
        w[0][1, 5] = 0.21
        w[1][0, 5] = 0.7
        before = [a.copy() for a in w]
        caps = {"question": 0.32}
        with self.assertRaises(ValueError):
            verify_caps([a.T.ravel().tolist() for a in w], caps)
        report = {"step": 48, "cells": 128, "limited": 1, "changed": 2, "removed": 0.1462}
        project(w, caps, 48, report)
        self.assertAlmostEqual(sum(w[k][0].sum(dtype=float) for k in (0, 2)), 0.32)
        self.assertLess(w[0][0, 5], before[0][0, 5])
        self.assertLess(w[2][0, 12], before[2][0, 12])
        np.testing.assert_array_equal(w[1], before[1])
        for a, b in zip(w, before, strict=True):
            np.testing.assert_array_equal(a[1:], b[1:])
        verify_caps([a.T.ravel().tolist() for a in w], caps)

    def test_outgoing_limit_applies_to_the_same_source_across_all_destinations(self):
        matrices = [np.full((128, 32), FLOOR, dtype=np.float32) for _ in range(3)]
        matrices[1][0, 0:2] = [0.3, 0.2]
        matrices[1][1, 0] = 0.1
        published = [w.T.ravel().tolist() for w in matrices]
        with self.assertRaises(ValueError):
            verify_caps(published, {"code": 0.24})
        report = {"step": 48, "cells": 128, "limited": 1, "changed": 2, "removed": 0.263}
        project(matrices, {"code": 0.24}, 48, report)
        self.assertAlmostEqual(matrices[1][0, :].sum(dtype=float), 0.24)
        self.assertEqual(matrices[1][1, 0], np.float32(0.1))
        verify_caps([w.T.ravel().tolist() for w in matrices], {"code": 0.24})
