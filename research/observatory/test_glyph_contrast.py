"""Contrasts of synthetic matched file tests with no model or VM."""
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from . import glyph_contrast as gc, journal, rest_test
from .test_rest_test import sessions
from .test_social_test import rewrite


def trace(sequence):
    result, last = [], []
    for key in sequence:
        sent = [] if key == "-" else [key]
        pulses = [[1] if key == "a" else [], [1] if key == "d" else []]
        result.append(dict(keys=sent, sent=sent, released=True, arrivals_us=pulses,
                           motor=list(map(len, pulses)), executed=last))
        last = sent
    return result


class GlyphContrastTests(unittest.TestCase):
    def test_timing_count_and_timed_choice_have_separate_prefixes(self):
        left = trace("a-d"+"-"*21)
        right = trace("ad-"+"-"*21)
        right[0]["arrivals_us"] = [[2], []]
        r = gc.motor(left, right)
        self.assertEqual(r["first_timing_equal_counts"], 1)
        self.assertEqual(r["first_counts"], 2)
        self.assertEqual(r["first_action"], 2)
        self.assertEqual(r["common_output_windows"], 1)
        self.assertEqual(r["checked_through"], 2)
        self.assertIsNone(r["first_press_difference"])
        self.assertEqual(r["common_presses"], 2)
        self.assertEqual(r["first_copy"], 3)
        self.assertEqual(gc.motor(left, left)["checked_through"], 24)
        self.assertEqual(gc.motor(left, trace("a"+"-"*23))["first_press_difference"], 2)
        right[1]["executed"] = []
        with self.assertRaisesRegex(ValueError, "copies"):
            gc.motor(left, right)

    def test_only_first_real_frames_for_static_bounds(self):
        with tempfile.TemporaryDirectory() as work:
            paths = sessions(Path(work), "restK71", "K")
            folder = paths[1]
            # A narrow change at the divergent window must count. Pixels from
            # later decisions cannot influence the initial full-frame calculation.
            frame = Image.new("RGB", (1280, 800), "white")
            frame.putpixel((278, 86), (0, 0, 0))
            for y in range(86, 104):
                frame.putpixel((332, y), (0, 0, 0))
            ppm = folder/"changed.ppm"
            frame.save(ppm)
            meta = journal.validated(folder)
            rows = list(journal.entries(folder))
            rows[1]["image"] = journal.save_frame(folder, ppm)
            rewrite(folder/"journal.jsonl", rows)
            journal.store(folder/"meta.json", dict(meta, journal_sha256=journal.fingerprint(folder/"journal.jsonl")))
            result = gc.audit(paths, rest_test.GLYPH, rest_test.TASKS)
            json.dumps(result, allow_nan=False)
            self.assertEqual(result["motor"]["first_action"], 2)
            self.assertEqual(len(result["windows"]), 2)
            self.assertEqual(result["clean_prefix"], 1)
            self.assertEqual(result["single_column_windows"], [2])
            self.assertEqual(result["non_glyph_windows"], [2])
            self.assertEqual(result["windows"][1]["outside_roi"], 18)
            self.assertEqual(result["windows"][1]["adjacent_column"], 0)
            self.assertNotIn("caret_column", result["windows"][1])
            self.assertEqual(result["windows"][1]["outside_xyxy_exclusive"], [332, 86, 333, 104])
            for n in ("32", "64", "128", "256"):
                grid = result["still"]["grids"][n]
                self.assertEqual(grid["changed_channels"], 1)
                self.assertEqual(len(grid["channel_ids"]), 1)
                bounds = grid["bounds"]
                self.assertEqual([s["elapsed_us"] for s in bounds], [49999, 399999, 1199999])
                self.assertTrue(.5 < bounds[0]["upper"] <= bounds[1]["upper"] <= bounds[2]["upper"] <= 1)
            with self.assertRaisesRegex(ValueError, "wrong task"):
                gc.audit(paths[::-1], rest_test.GLYPH, rest_test.TASKS)
            with self.assertRaisesRegex(ValueError, "rectangle"):
                gc.audit(paths, (1279, 0, 2, 1), rest_test.TASKS)
            frame.save(folder/"frames"/(rows[0]["image"]+".png"))
            with self.assertRaisesRegex(ValueError, "changed model input"):
                gc.audit(paths, rest_test.GLYPH, rest_test.TASKS)

    def test_single_target_and_common_checkpoint_are_required(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            first = sessions(root, "restK71", "K")
            other = sessions(root, "restF71", "F")
            with self.assertRaisesRegex(ValueError, "shared parent"):
                gc.audit([first[0], other[1]], rest_test.GLYPH, rest_test.TASKS)
            with self.assertRaisesRegex(ValueError, "one A/D"):
                gc.audit(first, rest_test.GLYPH, ["Code aa", "Code ad"])
