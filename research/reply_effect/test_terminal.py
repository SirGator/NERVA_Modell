from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from . import terminal as t


GRID = dict(width=3, height=2, columns=5)


def terminal():
    # Prompt, block cursor, two letters on line one and one on line two.
    blank = np.zeros((8, 15, 3), dtype=np.uint8)
    blank[2:4, :9] = 9
    blank[2:4, 9:12] = 255
    text = blank.copy()
    text[2:4, 9:15] = np.arange(1, 7)[None, :, None]
    text[4:6, :3] = np.arange(7, 10)[None, :, None]
    text[4:6, 3:6] = 255
    return blank, text


def feedback(i):
    return dict(i=i, arm="I", phase="lesson", reply_to=i-1, input_start=42, input_end=73,
                seen=90, decided=91, example=None, feedback={"text": "abc"},
                before="empty", after="response", sent="a", stimulus="cue", demonstration="cue",
                net=dict(start=1, end=50, drive=[1, 0], views=[[1], [4], []]))


class TerminalTests(unittest.TestCase):
    def test_wrapped_text_leaves_each_line_and_cursor_in_place(self):
        blank, text = terminal()
        changes = t.controls(blank, text, 3, (9, 2), GRID)
        mirror = changes["mirror"]
        np.testing.assert_array_equal(mirror[2, 9:, 0], [6, 5, 4, 3, 2, 1])
        np.testing.assert_array_equal(mirror[4, :3, 0], [9, 8, 7])
        np.testing.assert_array_equal(np.sort(mirror, axis=1), np.sort(text, axis=1))
        for rgb in changes.values():
            np.testing.assert_array_equal(rgb[2:4, :9], text[2:4, :9])
            np.testing.assert_array_equal(rgb[4:6, 3:], text[4:6, 3:])
        self.assertFalse(changes["erase"][2:4, 9:].any())
        self.assertFalse(changes["erase"][4:6, :3].any())
        self.assertTrue(np.all(blank[2:4, 9:12] == 255))

    def test_reject_unrelated_changes_or_wrong_length(self):
        blank, text = terminal()
        with self.assertRaisesRegex(ValueError, "calibrated"):
            t.controls(blank, text, 2, (9, 2), GRID)
        text[0, 0] = 1
        with self.assertRaisesRegex(ValueError, "calibrated"):
            t.controls(blank, text, 3, (9, 2), GRID)

    def test_use_capture_time_and_exclude_blind_or_stale_replies(self):
        row = feedback(8)
        marker = t.marker(row)
        self.assertEqual((marker["frame_t"], marker["journal_index"], marker["display_window"]),
                         (73, 8, 9))
        for patch_fields in [dict(phase="blind"), dict(reply_to=6), dict(after="empty"),
                             dict(input_end=91), dict(decided=80)]:
            with self.assertRaises(ValueError):
                t.marker(dict(row, **patch_fields))

    def test_all_alternatives_start_from_the_last_unmodified_state(self):
        blank, text = terminal()
        a = blank.copy()
        a[2:4, 9:12] = 1
        calls = []

        def fake_step(recording, state, row, after, dest):
            calls.append((state.name, after))
            dest.write_bytes(b"state")
            if after == "response":
                return "a", row["net"]
            if after == "empty":
                return None, dict(row["net"], drive=[0, 0])
            return "d", dict(row["net"], drive=[0, 1])

        with TemporaryDirectory() as work:
            root = Path(work)
            unit = dict(start=0, count=2, parent="prior", child="I")
            recording = SimpleNamespace(folder=root, work=root, rows=[feedback(1), feedback(2)],
                                        files={}, templates={"a": "letter"}, path=lambda name: root/name,
                                        meta=dict(units=[unit], blank="empty", checkpoints={"I": "saved"}))
            images = {"empty": blank, "letter": a, "response": text}
            with (patch.object(t.rate_audit, "frame", side_effect=lambda _, k: images[k]),
                  patch.object(t, "step", side_effect=fake_step),
                  patch.object(t.journal, "fingerprint", return_value="saved")):
                events = t.compare(recording, GRID)
            self.assertEqual(calls, [(state, after) for state in ("prior", "original-1.nvm")
                                     for after in ("response", "empty", "control", "control")])
            self.assertTrue(all(e[m]["choice"] and e[m]["drive"] for e in events for m in t.MODES))
            self.assertTrue(all(e["cursor_choice"] for e in events))
            self.assertEqual(events[0]["original_key"], "a")
            self.assertIsNone(events[0]["blank"]["key"])
            self.assertEqual(events[0]["erase"]["key"], "d")
