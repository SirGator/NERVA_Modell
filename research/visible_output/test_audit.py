import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from . import audit as v


def captures():
    return [dict(frame=f, repeated=r, captured=t, start=10)
            for f, r, t in [(0, 0, 10), (1, 0, 20), (4, 2, 45), (7, 2, 78)]]


class OutputTests(unittest.TestCase):
    def setUp(self):
        # Two distinct synthetic masks, independent of the installed fonts.
        self.prompt = np.full((2, v.HEIGHT, v.WIDTH), 255, dtype=np.int16)
        self.prompt[0, 6:14, 2:6] = 0
        self.prompt[1, 3:14, 5:8] = 0
        self.glyphs = v.alphabet([("a", self.prompt[:1]), ("d", self.prompt[1:])])

    def line(self, suffix):
        return np.stack([self.glyphs[c] for c in ("ad"+suffix).ljust(v.COLUMNS)])

    def test_requires_distinct_and_consistent_prompt_glyphs(self):
        with self.assertRaisesRegex(ValueError, "both"):
            v.alphabet([("a", self.prompt[:1])])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            v.alphabet([("ad", self.prompt[[0, 0]])])
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            v.alphabet([("ad", self.prompt), ("a", self.prompt[1:])])

    def test_caret_is_only_allowed_at_the_end(self):
        for suffix in ("", "|", "a", "da", "da|"):
            self.assertEqual(v.decode(self.line(suffix), self.prompt, self.glyphs), suffix.rstrip("|"))
        for invalid in ("a|d", "a d", "a||"):
            self.assertIsNone(v.decode(self.line(invalid), self.prompt, self.glyphs))
        damaged = self.line("d")
        damaged[0] = self.prompt[1]
        self.assertIsNone(v.decode(damaged, self.prompt, self.glyphs, v.VIDEO_TOLERANCE))

    def test_compression_tolerance_applies_only_to_the_camera(self):
        noisy = self.line("a|") - 2
        self.assertIsNone(v.decode(noisy, self.prompt, self.glyphs))
        self.assertEqual(v.decode(noisy, self.prompt, self.glyphs, v.VIDEO_TOLERANCE), "a")
        noisy[2] = 128
        self.assertIsNone(v.decode(noisy, self.prompt, self.glyphs, v.VIDEO_TOLERANCE))

    def test_only_real_captures_strictly_after_last_event(self):
        clock = captures()
        self.assertEqual(v.tail_indices(clock, 10, 20), [4, 7])
        self.assertEqual(v.tail_indices(clock, 10, 45), [7])
        self.assertEqual(v.tail_indices(clock, 10, 78), [])
        for change in (dict(repeated=0), dict(frame=6), dict(captured=44), dict(start=9)):
            with self.assertRaisesRegex(ValueError, "clock"):
                v.tail_indices([*clock[:-1], dict(clock[-1], **change)], 10, 20)

    def test_incomplete_or_extra_movie_frame_is_rejected(self):
        size = v.HEIGHT*v.COLUMNS*v.WIDTH
        for count in (0, 1, 3):
            with patch.object(v.subprocess, "check_output", return_value=bytes(count*size)):
                with self.assertRaisesRegex(ValueError, "frame count"):
                    v.camera(Path("."), [4, 7])

    def check_trial(self, frames, tail, last_event=20, silent=False):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            (path/"clock.jsonl").write_text("\n".join(map(json.dumps, captures())))
            (path/"actions.jsonl").write_text(json.dumps(dict(t=last_event)))
            (path/"guest.mp4").write_bytes(b"mock camera")
            # The first decision is withheld. The last one is not yet a sensor input.
            rows = [dict(sent=[], keys=["d"], image=0, decided=13),
                    dict(sent=["a"], keys=["a"], image=1, decided=15),
                    dict(sent=["d"], keys=["d"], image=2, decided=19)]
            if silent:
                for row in rows:
                    row.update(sent=[], keys=[])
            trial = v.Trial(path, dict(clock=10, journal_sha256="hash"), rows, "ad", self.prompt)
            with patch.object(v, "sensor", side_effect=[self.line(s) for s in frames]), \
                    patch.object(v, "camera", return_value=[self.line(s) for s in tail]) as camera:
                report = v.check(trial, self.glyphs)
                if last_event >= 45:
                    camera.assert_not_called()
                else:
                    camera.assert_called_once_with(path, [4, 7])
            json.dumps(report, allow_nan=False)
            return report

    def test_silence_is_not_missing_evidence(self):
        report = self.check_trial(["", "|", ""], ["|", ""], silent=True)
        self.assertEqual(report["visible_length"], 0)
        self.assertIsNone(report["last_press_window"])
        self.assertIs(report["matches_sent"], True)
        self.assertEqual(len(report["video_sha256"]), 64)

    def test_camera_and_input_evidence_are_independent(self):
        report = self.check_trial(["", "|", "a|"], ["ad", "ad|"])
        self.assertTrue(report["matches_sent"])
        self.assertEqual(report["presses"], 2)
        self.assertEqual(report["input_mismatches"], [])
        self.assertEqual(report["unreadable_inputs"], [])
        report = self.check_trial(["", "a d", "d"], ["ad|", "ad"])
        self.assertEqual(report["unreadable_inputs"], [2])
        self.assertEqual(report["input_mismatches"], [3])
        self.assertTrue(report["matches_sent"])

    def test_mismatch_and_missing_evidence_are_distinct(self):
        for tail, status, match in [
                (["a", "a|"], "mismatch", False),
                (["aa", "aa"], "mismatch", False),
                (["ada", "ada"], "mismatch", False),
                (["a", "ad"], "unstable", None),
                (["a d", "ad"], "unreadable", None)]:
            report = self.check_trial(["", "", "a"], tail)
            self.assertEqual(report["status"], status)
            self.assertIs(report["matches_sent"], match)
        report = self.check_trial(["", "", "a"], ["ad"], last_event=45)
        self.assertEqual(report["status"], "insufficient_captures")
        self.assertIsNone(report["matches_sent"])
