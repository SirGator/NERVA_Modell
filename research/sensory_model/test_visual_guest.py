"""Validate delayed updates per contact, per window and across the native QEMU controls."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from . import audit_visual_guest as audit
from . import visual_guest as study


def probe():
    return {
        "id": 12,
        "integrations": 100,
        "signal_integrations": 40,
        "requests": 6,
        "requests_without_change": 5,
        "changes": 1,
        "max_request": 0.001,
        "requested": [0.0012, -0.0001],
        "published": [0.001, 0.0],
        "clipped": [0.0, 0.0],
        "rounding": [0.0, 0.0],
        "carry": [0.0, 0.0001],
    }


def frame():
    return {
        "end": 50000,
        "changes": 1,
        "learning": {
            "start_us": 1,
            "end_us": 50000,
            "tagged": 1,
            "signal_cells": 1,
            "tagged_with_signal": 1,
            "weight_changes": 1,
            "delayed": [probe()],
        },
    }


class LiveLearning(TestCase):
    def test_guest_observations_and_control_windows(self):
        x = study.read(study.ARCHIVE)
        measures = audit.evaluate(x)
        self.assertEqual(measures["same_direct_and_accumulated_requests"], list(range(1, 41)))
        for name in ("auto", "carry"):
            self.assertEqual(measures[name]["learning"]["counts"]["requests"], 55_330_410)
            self.assertEqual(measures[name]["learning"]["final"]["tagged_with_signal"], 556)
            for key in ("core", "motor", "keys"):
                self.assertEqual(measures[name]["different_windows"][key], [])
        self.assertEqual(measures["auto"]["learning"]["contacts_net_changed"], 0)
        self.assertEqual(measures["carry"]["learning"]["contacts_net_changed"], 524)
        self.assertEqual(measures["carry"]["totals"]["weight_changes"], 51_824)
        self.assertEqual(len(measures["quiet"]["different_windows"]["keys"]), 12)
        self.assertEqual(measures["pair"]["different_windows"]["keys"], [12, 17, 31, 32])
        v = x["untapped"]
        v["screen"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "screen"):
            audit.evaluate(x)
        v["screen"] = x["auto"]["screen"]
        v["frames"][0]["keys"] = "meta_r"
        with self.assertRaisesRegex(ValueError, "trajectory"):
            audit.evaluate(x)
        for field, value in (("seed", 43), ("feedback_enabled", False), ("weight_changes", 1)):
            other = v | {"report": v["report"] | {field: value}}
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit.check_run("untapped", other)

    def test_one_shared_guest_configuration(self):
        self.assertEqual(study.OPTIONS[0], "smoke")
        self.assertEqual(tuple(study.CONDITIONS), audit.CONDITIONS)
        self.assertEqual(study.CONDITIONS["auto"], ("--learning-audit",))
        self.assertEqual(study.CONDITIONS["quiet"], ("--learning-audit", "--no-neuromodulation"))
        self.assertEqual(study.CONDITIONS["carry"][-1], "three-accumulated")
        self.assertEqual(study.CONDITIONS["pair"][-1], "pair")
        with self.assertRaises(ValueError):
            audit.evaluate({})

    def test_only_carry_can_keep_small_contributions_across_windows(self):
        v = frame()
        w = deepcopy(v)
        w["end"] = w["learning"]["end_us"] = 100000
        w["learning"]["start_us"] = 50001
        w["learning"]["delayed"][0]["carry"] = [0.0001, 0.0002]
        x = audit.summarize("carry", [v, w])
        self.assertEqual(x["counts"]["requests"], 12)
        self.assertEqual(x["contacts_net_changed"], 1)
        self.assertEqual(x["absolute_net_change"], 0.002)
        self.assertEqual(x["final_absolute_carry"], 0.0002)
        self.assertLess(x["max_balance_error"], 1e-18)
        for series, arm in (([v], "auto"), ([w], "carry"), ([v], "quiet"), ([v], "pair")):
            with self.subTest(arm=arm), self.assertRaises(ValueError):
                audit.summarize(arm, series)

    def test_damaged_ledgers_are_rejected(self):
        for field, val in (
            ("requests", 4),
            ("requests_without_change", 7),
            ("requested", [0.001, 0.0]),
            ("changes", 0),
            ("rounding", [0.001, -0.002]),
            ("carry", [0, 0]),
            ("clipped", [0.0, float("nan")]),
            ("max_request", 2),
            ("id", -1),
            ("signal_integrations", 0),
            ("integrations", True),
        ):
            v = frame()
            v["learning"]["delayed"][0][field] = val
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit.summarize("carry", [v])
        for field, val in (
            ("start_us", 2),
            ("end_us", 99999),
            ("signal_cells", 0),
            ("weight_changes", 0),
            ("tagged_with_signal", 2),
            ("delayed", [probe(), probe()]),
        ):
            v = frame()
            v["learning"][field] = val
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit.summarize("carry", [v])

    def test_preserve_existing_observations(self):
        with TemporaryDirectory() as d:
            target = Path(d) / "measure.json.xz"
            v = frame()
            study.save(target, v)
            self.assertEqual(study.read(target), v)
            study.save(target, v)
            with self.assertRaises(ValueError):
                study.save(target, {"different": True})
            self.assertEqual(study.read(target), v)
