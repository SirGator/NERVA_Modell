"""Synthetic Mousepad cells and timeline checks. No external font required."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from . import type_line as tl


def strip(points, target, suffix=""):
    w, h = tl.GRID[points]
    data = np.full((h, 58*w), 255, dtype=np.int16)
    for i, key in enumerate(target+"9"+suffix, 30):
        x = i*w
        start = x+1 if key == "a" else x+w//2
        data[3:-3, start:start+w//3] = 0
    x = (32+len(suffix))*w
    data[:, x-(points == 28):x+1] = 13
    return data


def refs(points):
    return tl.templates([strip(points, target) for target in "ad"], points)


class LineTests(unittest.TestCase):
    def test_one_and_two_column_carets_and_full_output_length(self):
        for points in tl.GRID:
            alphabet = refs(points)
            self.assertIsNotNone(alphabet)
            for i, target in enumerate("ad"):
                for suffix in ("", "d", "ada", "ad"*12):
                    line = strip(points, target, suffix)
                    self.assertEqual(tl.decode(line, points, alphabet, i), (suffix, None))
                    self.assertEqual(tl.decode(line-2, points, alphabet, i, 5), (suffix, None))
                    self.assertIsNone(tl.decode(line-2, points, alphabet, i)[0])

    def test_unknown_cells_missing_cursor_and_changed_prompt(self):
        glyphs = refs(10)
        self.assertIsNone(tl.templates([strip(10, "a")]*2, 10))
        bad = strip(10, "a", "a")
        bad[:, 32*8:33*8] = 150
        self.assertEqual(tl.decode(bad, 10, glyphs, 0), (None, "ambiguous_cell"))
        bad[:, 33*8] = 255
        self.assertEqual(tl.decode(bad, 10, glyphs, 0), (None, "caret"))
        bad = strip(10, "a", "d")
        bad[3:12, 35*8:36*8] = 0
        self.assertEqual(tl.decode(bad, 10, glyphs, 0), (None, "pixels_after_caret"))
        self.assertEqual(tl.decode(strip(10, "a"), 10, glyphs, 1), (None, "changed_prompt"))

    def test_distinct_clock_captures_after_last_action(self):
        records = [dict(start=0, frame=i, captured=t, repeated=n)
                   for i, t, n in [(0, 3, 0), (2, 20, 1), (3, 30, 0), (6, 60, 2)]]
        self.assertEqual(tl.captures(records, 0, 20), [3, 6])
        self.assertEqual(tl.captures(records, 0, 30), [6])
        records[-1]["repeated"] = 1
        with self.assertRaisesRegex(ValueError, "clock"):
            tl.captures(records, 0, 20)
        with patch.object(tl.subprocess, "check_output", return_value=bytes(3*800*1280)):
            with self.assertRaisesRegex(ValueError, "frame count"):
                tl.camera(Path("film.mp4"), [3, 6])

    def test_readability_and_key_correctness_are_separate(self):
        for lines, expected in [(["d", "a"], "unstable"), (["a", None], "unreadable"),
                                ([], "insufficient_captures")]:
            result = tl.verdict(lines, "a", "a")
            self.assertEqual(result["status"], expected)
            self.assertIsNone(result["matches_sent"])
            self.assertIsNone(result["exact_visible"])
        result = tl.verdict(["d", "d"], "a", "d")
        self.assertEqual(result["status"], "mismatch")
        self.assertTrue(result["exact_visible"])
        self.assertFalse(tl.verdict(["", ""], "", "a")["exact_visible"])

    def test_sensor_precedes_current_press_and_camera_follows_it(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder/"actions.jsonl").write_text('{"t":44}\n')
            clock = [dict(start=0, frame=i, captured=(i+1)*10, repeated=0) for i in range(6)]
            (folder/"clock.jsonl").write_text("".join(json.dumps(r)+"\n" for r in clock))
            (folder/"guest.mp4").write_bytes(b"fixture")
            rows = [dict(sent=k, keys=k, decided=10*(i+1)) for i, k in enumerate([["a"], [], [], ["d"]])]
            before = [strip(28, "a", text) for text in ("", "d", "a", "a")]
            before[2][:, 33*22] = 255
            camera = np.full((800, 1280), 255, np.uint8)
            camera[81:125, 3:1279] = strip(28, "a", "ad")
            with patch.object(tl, "sensor", side_effect=before), patch.object(tl, "camera", return_value=[camera]*2):
                result = tl.check(folder, dict(clock=0, journal_sha256="fixture"), rows, 28, refs(28), 0)
            self.assertEqual(result["input_matches"], 2)
            self.assertEqual(result["input_mismatches"], [dict(window=2, expected="a", visible="d")])
            self.assertEqual(result["unreadable_inputs"], [dict(window=3, reason="caret")])
            self.assertEqual(result["final_frames"], [4, 5])
            self.assertEqual(result["visible_text"], "ad")
            self.assertEqual(result["status"], "match")
