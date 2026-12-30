"""Check matched resource controls, pulse timing and the absence of a task label."""

from unittest import TestCase

from . import audit_time_suppression as audit
from .clock_replay import front
from .onset_replay import Tissue
from .time_suppression import designs


class Suppression(TestCase):
    def test_open_design_and_independent_budget(self):
        plans = designs()
        self.assertEqual(set(plans), audit.NAMES)
        for k, spec in plans.items():
            self.assertEqual(spec["config"]["clock"], audit.expected_clock(k))
            self.assertEqual(spec["modes"], audit.MODES)
            network = spec["config"]
            large = "onset" in network["clock"]
            result = {
                "training": [None] * 96,
                "timed_visual": network,
                "cells": 1321 if large else 937,
                "contacts": 30432 if large else 21984,
                "weights": [None] * (5 if large else 3),
            }
            row = {"description": {"name": k, "spec": spec}, "records": [{"response": result}] * 2}
            audit.check_design(row, audit.expected_clock(k), audit.MODES)
            result["contacts"] -= 1
            with self.assertRaises(ValueError):
                audit.check_design(row, audit.expected_clock(k), audit.MODES)

    def test_equal_contacts_different_timing(self):
        external = {
            1: (1 << 16) - 1,
            1601: ((1 << 10) - 1) << 24,
            1801: ((1 << 8) - 1) << 34,
            2001: ((1 << 6) - 1) << 42,
        }
        found = []
        clocks = designs()
        for name, expected in [("h4", 1851), ("zero", 1651), ("late", 1651)]:
            config = clocks[name]["config"]
            region = Tissue(31, config)
            cells, _ = region(external)
            found.append(cells)
            emitted, released = front(external, config["clock"], cells)
            self.assertEqual([at for at, v in emitted.items() if (v >> 931) & 63], [expected])
            self.assertEqual(released, {expected + 550: ((1 << 24) - 1) << 24})
        self.assertEqual(found[0], found[1])
        self.assertEqual(found[0], found[2])
