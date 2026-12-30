"""Exercise physical timing controls and independent replay of unlabelled flashes."""

from collections import Counter
from unittest import TestCase

from sensory_organization.temporal import mask

from . import audit_timing_pairs as audit
from .clock_replay import front
from .orienting import exposure
from .timing_pairs import designs


class PairedTiming(TestCase):
    def test_equal_budgets_and_matched_test_schedules(self):
        plans = designs()
        self.assertEqual(set(plans), audit.NAMES)
        for name, spec in plans.items():
            clock, mode = audit.expected(name)
            self.assertEqual(spec["timing_exposure"], mode)
            self.assertEqual(spec["config"]["clock"], clock)
            self.assertEqual(spec["modes"], audit.MODES)
            network = spec["config"]
            z = {
                "training": [None] * 192,
                "timed_visual": network,
                "cells": 1513,
                "contacts": 29664,
                "weights": [None] * 5,
            }
            row = {"description": {"name": name, "spec": spec}, "records": [{"response": z}] * 2}
            audit.check_design(row, clock, audit.MODES, lessons=192)
            z["cells"] -= 192
            with self.assertRaises(ValueError):
                audit.check_design(row, clock, audit.MODES, lessons=192)

    def test_only_the_first_of_each_pair_inhibits(self):
        clock, _ = audit.expected("h4")
        # Cell 0 wins over cell 1 even when supplied out of order.
        tissue = {201: (1 << 1) | (1 << 383), 21: (1 << 0) | (1 << 2) | (1 << 3)}
        out, eye = front({}, clock, tissue)
        self.assertEqual(eye, {})
        self.assertEqual(
            {t: b >> 1321 for t, b in out.items() if b >> 1321}, {41: 3, 221: 1 << 191}
        )

    def test_spatially_matched_flashes_have_no_demonstration(self):
        for seed in audit.SEEDS:
            for i in range(96):
                a, b, c = [exposure(seed, i, k) for k in ("split", "together", "silent")]
                for lesson in (a, b, c):
                    self.assertIsNone(lesson["effect"])
                    self.assertFalse(lesson["frozen"])
                self.assertEqual((c["cue"], c["frames"], b["frames"]), ([], [], []))
                self.assertEqual(len(b["cue"]), 20)
                field = {1: mask(a["cue"]), a["frames"][0]["at"] + 1: mask(a["frames"][0]["cue"])}
                self.assertEqual(field, audit.flashes(seed, i, "split"))
                self.assertEqual(field[1] | field[181], mask(b["cue"]))
                self.assertEqual({1: mask(b["cue"])}, audit.flashes(seed, i, "together"))
        with self.assertRaises(ValueError):
            exposure(31440, 0, "unknown")

    def test_audit_rejects_a_hidden_teacher_or_a_changed_downstream_weight(self):
        meta = {"seed": 31440, "spec": {"timing_exposure": "silent"}}
        trial = {"events": [], "changes": [0] * 5}
        z = {
            "training": [None] * 96 + [trial] * 96,
            "boundaries": [None] * 96 + [{"changed": 0, "removed": 0}] * 96,
        }
        inner = {"events": [[1, format(1 << 674, "x")]]}
        base = {"training": [None] * 96 + [inner] * 96}
        counts = Counter()
        audit.verify_exposure(meta, z, base, counts)
        self.assertEqual(counts["exposures"], 96)
        trial["changes"][0] = 1
        with self.assertRaises(ValueError):
            audit.verify_exposure(meta, z, base, Counter())
        trial["changes"][0] = 0
        inner["events"].append([6201, format(255 << 128, "x")])
        with self.assertRaises(ValueError):
            audit.verify_exposure(meta, z, base, Counter())
