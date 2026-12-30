"""Audit matched contact sets and distinguish emitted keys from raw motor counts."""

import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from . import journal
from . import open_forks as study


class Contacts(unittest.TestCase):
    def setUp(self):
        self.parts = [[0, 1], [2, 3]]
        self.cuts = {
            "local": [[1, 0, 1, False, 0.4, 700]],
            "between": [[2, 2, 1, False, 0.5, 800]],
            "copies": [[10 + i, 109 + i // 3, i % 3, False, 0.9, 1500] for i in range(315)],
            "swaps": [[2, 2, 1, False, 0.5, 800], [3, 3, 0, False, 0.1, 1000]],
        }

    def test_matched_but_not_necessarily_equal_weight(self):
        report = study.check_cuts(self.cuts, self.parts)
        self.assertEqual(report["local"]["count"], report["between"]["count"])
        self.assertNotEqual(report["local"]["weight"], report["between"]["weight"])
        self.assertEqual(report["copies"]["count"], 315)
        self.assertEqual(report["swaps"], {"changed": 1, "pairs": 1, "moved": 0.4})

    def test_incomplete_or_unmatched_controls_fail(self):
        for name, field, value in [
            ("between", 0, 1),
            ("between", 1, 0),
            ("between", 2, 0),
            ("local", 3, True),
            ("copies", 1, 205),
            ("swaps", 2, 2),
            ("swaps", 3, True),
        ]:
            with self.subTest(name=name, field=field):
                cuts = deepcopy(self.cuts)
                cuts[name][0][field] = value
                with self.assertRaises(ValueError):
                    study.check_cuts(cuts, self.parts)


class Measurement(unittest.TestCase):
    def setUp(self):
        self.row = {
            "i": 0,
            "motor": [4, 0],
            "keys": ["a"],
            "sent": ["a"],
            "start": 1,
            "end": 50000,
            "feedback": 3,
            "copies": 3,
            "formed": 0,
            "removed": 0,
            "regions": [[0, 0, None, 0] for _ in range(11)],
            "identical": True,
        }
        self.row["regions"][1][0] = 2
        self.row["regions"][0][3] = 50  # Only core maintenance enters Step.
        self.arms = {
            k: dict(
                self.row,
                core=[0, 2],
                sensory=4,
                changes=0,
                core_homeostasis=0,
                copies=0 if k.endswith("_no_copy") else 3,
            )
            for k in study.ARMS
        }

    def check(self, arms):
        study.check_window(self.row, arms, "desktop", ["a", "b"], 2)

    def test_offline_tape_and_learning_guards(self):
        self.check(self.arms)
        for arm, field in [
            ("intact", "core_homeostasis"),
            ("local", "changes"),
            ("pair_only", "formed"),
            ("pair_only", "core_homeostasis"),
            ("no_learning", "changes"),
            ("between_no_copy", "copies"),
            ("between", "start"),
            ("swapped", "sensory"),
        ]:
            broken = deepcopy(self.arms)
            broken[arm][field] += 1
            with self.assertRaises(ValueError):
                self.check(broken)

    def test_identical_motor_counts_and_other_key_are_distinct(self):
        a, b = self.arms["frozen"], self.arms["pair_only"]
        a["sent"], b["sent"] = ["kp_4", "kp_5", "q"], ["kp_6", "kp_5", "a"]
        delta = study.difference(a, b)
        self.assertFalse(delta["motor_changed"])
        self.assertTrue(delta["replaced"])
        self.assertTrue(delta["movement_changed"])
        self.assertFalse(delta["button_changed"])
        self.assertTrue(delta["keyboard_changed"])
        self.assertTrue(study.difference(a | {"sent": []}, b)["lost"])
        self.assertTrue(study.difference(a, b | {"sent": []})["gained"])

    def test_first_discrepancy_keeps_absolute_recording_index(self):
        first, totals, contrasts = {}, {}, {}
        self.arms["frozen"]["keys"] = ["b"]
        for i in (0, 10, 20):
            study.measure(
                self.row | {"i": i},
                self.arms,
                {"mode": "desktop", "config": {"cells": 2}},
                {"keys": ["a", "b"]},
                totals,
                contrasts,
                first,
            )
        self.assertEqual(first["frozen_vs_intact"], 0)
        self.assertEqual(contrasts["frozen_vs_intact"]["sent_changed"], 3)
        self.assertNotIn("no_learning_vs_intact", first)


@unittest.skipUnless(study.BINARY.exists(), "build the pinned open-forks observer")
class NativeReplay(unittest.TestCase):
    def test_exact_recorded_continuation_and_rejection_of_changed_checkpoint(self):
        config = {
            "seed": 33024,
            "cells": 256,
            "resolution": 16,
            "rgb": False,
            "coding": "poisson",
            "keyboard": "full",
            "plastic": True,
            "feedback": True,
            "fanout": 4,
            "architecture": "cortical",
            "distributed": True,
            "verify": True,
            "hemispheres": {"sizes": [64] * 4, "bridges": 1, "tissue": {"Clusters": 4}},
        }
        with tempfile.TemporaryDirectory() as work, patch.object(journal, "BINARY", study.BINARY):
            frame = Path(work) / "input.ppm"
            frame.write_bytes(b"P6\n16 16\n255\n" + bytes([90, 120, 105]) * 256)
            source, child = (Path(work) / name for name in ("source", "child"))
            pending = []
            for folder, n in [(source, 2), (child, 11)]:
                (folder / "frames").mkdir(parents=True)
                key = journal.save_frame(folder, frame)
                model = folder / "model.nvm"
                log = folder / "journal.jsonl"
                parent = folder == child
                load = source / "model.nvm" if parent else None
                with (
                    journal.process(config, load_model=load, save_model=model) as (
                        header,
                        query,
                        _,
                    ),
                    log.open("x") as stream,
                ):
                    journal.store(folder / "header.json.gz", header)
                    for i in range(n):
                        row = query(journal.observation(frame, pending, None))
                        row.update(
                            i=i,
                            image=key,
                            executed=pending,
                            sent=row["keys"],
                            formed=len(row["growth"]),
                            removed=len(row["pruned"]),
                        )
                        print(journal.compact(row), file=stream)
                        pending = row["sent"]
                journal.store(
                    folder / "meta.json",
                    {
                        "parent": str(source) if parent else None,
                        "parent_hash": journal.fingerprint(source / "meta.json")
                        if parent
                        else None,
                        "mode": "desktop",
                        "config": config,
                        "completed": True,
                        "apps": ["continue"],
                        "steps": n,
                        "observations": n,
                        "journal_sha256": journal.fingerprint(log),
                        "binary": journal.fingerprint(study.BINARY),
                        "native": {
                            "sha256": journal.fingerprint(model),
                            "last_sent": pending,
                            "offset": header.get("offset", 0) + n,
                        },
                    },
                )
            result = study.replay(child, observer=study.BINARY)
            self.assertTrue(result["verified"])
            self.assertEqual([x["i"] for x in result["isolated"]["panels"]], [0, 10])
            self.assertEqual(result["totals"]["frozen_no_copy"]["copies"], 0)
            model.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "checkpoint changed"):
                study.replay(child, observer=study.BINARY)


if __name__ == "__main__":
    unittest.main()
