"""Offline checks for the matched source experiment without a guest or private images."""

import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from . import contact_lesion as study


class Prefix(unittest.TestCase):
    def test_only_complete_contiguous_first_windows_are_accepted(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            journal = folder / "journal.jsonl"
            lines = ['{"i":' + str(i) + "}\n" for i in range(study.N)]
            journal.write_text("".join(lines))
            expected = study.prefix(folder)
            journal.write_text("".join(lines) + '{"i":')
            self.assertEqual(study.prefix(folder), expected)
            for changed in [lines[:-1], lines[::-1], [*lines[:-1], lines[-1].strip()]]:
                journal.write_text("".join(changed))
                with self.assertRaises(ValueError):
                    study.prefix(folder)

    def test_exact_core_event_time_and_pruning_required(self):
        row = {
            "i": 21,
            "removed": 4,
            "identical": True,
            "start": 1,
            "end": 50000,
            "motor": [1],
            "keys": ["a"],
            "sent": ["a"],
            "feedback": 3,
            "copies": 3,
            "formed": 0,
            "regions": [[0, 0, None, 0]] * 11,
        }
        detail = {"events": [[4, 10], [100, 261], [402, 520]], "pruned": study.IDS, "omitted": 0}
        live = row | {"events": [[261, 100]], "pruned": study.IDS, "homeostasis": 0}
        study.check_live(row, detail, live)
        for override in [{"events": [[261, 101]]}, {"pruned": study.IDS[:-1]}, {"motor": [0]}]:
            with self.assertRaises(ValueError):
                study.check_live(row, detail, live | override)


class Matching(unittest.TestCase):
    def test_matching_excludes_changed_route_and_repeated_source(self):
        header = {
            "hemispheres": {"parts": [list(range(n, n + 64)) for n in range(256, 512, 64)]},
            "cells": [[n, 0, 0, 0, 0, False] for n in range(256, 512)],
        }
        groups = [
            {"source": n, "ids": list(range(4 * n, 4 * n + 4)), "targets": [259, 260, 276, 330]}
            for n in (261, 262, 263)
        ]
        study.check_groups(groups, header)
        for override in [{"targets": [259, 260, 276, 290]}, groups[0], {"ids": [0, 1, 2, 3]}]:
            changed = deepcopy(groups)
            changed[2].update(override)
            with self.assertRaises(ValueError):
                study.check_groups(changed, header)

    def test_interaction_keeps_opposite_channel_effects(self):
        self.assertEqual(study.interaction([1, 1], [2, 1], [1, 2], [2, 2]), 0)
        self.assertEqual(study.interaction([1, 1], [2, 1], [1, 2], [3, 1]), 2)
        with self.assertRaises(ValueError):
            study.interaction([1, 1], [2, 1], [1, 2], [3])

    def test_no_deliveries_through_blocked_contacts(self):
        ref = {
            "core": [0] * 256,
            "arrivals": [[1] * 4],
            "events": [],
            "amplitude": [[0.2] * 4],
            "sent": ["a"],
            "motor": [1],
            "cancelled": 0,
            "homeostasis": 0,
        }
        panel = {"intact": ref}
        for name, counts in [
            ("local", [0, 0, 0, 1]),
            ("bridge", [1, 1, 1, 0]),
            ("both", [0, 0, 0, 0]),
        ]:
            panel["0_" + name] = ref | {"arrivals": [counts]}
        panel["0_both"].update(motor=[2], sent=["b"])
        result = {}
        study.record_panel(result, panel, [{"source": 261}])
        self.assertEqual(result["261"]["interaction"]["motor_l1"], 1)
        self.assertEqual(result["261"]["interaction"]["only_combined_changed_output"], 1)
        panel["0_bridge"]["arrivals"][0][-1] = 1
        with self.assertRaisesRegex(ValueError, "blocked"):
            study.record_panel({}, panel, [{"source": 261}])


if __name__ == "__main__":
    unittest.main()
