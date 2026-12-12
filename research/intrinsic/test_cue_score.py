"""Small synthetic controls for H136. No guest or archived data required."""
import unittest
from unittest.mock import patch

import numpy as np

from . import cue_score as cue


class CueChecks(unittest.TestCase):
    def setUp(self):
        image = np.zeros((800, 1280, 3), dtype=np.uint8)
        line = image[264:283, 381:411]
        line[3:7, 2:5] = 220
        line[:, 10] = 255
        self.before = image.tobytes()
        line[:, 20:] = line[:, 10:20]
        line[:, 10:20] = line[:, :10]
        self.after = image.tobytes()
        self.image = image

    def test_only_a_second_glyph_and_a_shifted_cursor_count(self):
        self.assertTrue(cue.visible_copy(self.before, self.after))
        self.assertFalse(cue.visible_copy(self.before, self.before))
        for x in (383, 393, 401):
            changed = self.image.copy()
            changed[268, x] = 0
            self.assertFalse(cue.visible_copy(self.before, changed.tobytes()))

    def example(self, letter, keys, copied):
        lab = dict(cue=[letter] if letter else [], after="before", trial=1, arm="coupled", task=14)
        rows = [dict(sent=[key] if key else []) for key in keys]
        rows[0].update(executed=[], image="before", after="after",
                       net=dict(local=dict(fired=[cue.PORTS.index("p")])))
        with patch.object(cue, "pixels", side_effect=[self.before, self.after if copied else self.before]):
            return cue.trial(None, [lab, *rows], {"p"})

    def test_keep_first_slot_first_tap_and_exact_stop_separate(self):
        once = self.example("p", ["p", None, None, None], True)
        loop = self.example("p", "pppp", True)
        late = self.example("p", [None, "p", None, None], False)
        blank = self.example(None, [None]*4, False)
        data = cue.score([once, loop, late, blank])
        s = data["letters"]
        self.assertEqual((s["n"], s["first"], s["first_sent"], s["once"]), (3, 2, 3, 1))
        self.assertEqual((s["opportunities"], s["repeats"], s["silent"]), (5, 3, 0))
        self.assertEqual((data["experienced"]["n"], data["no_demo"]["n"]), (3, 0))
        self.assertTrue(blank["silent"])
        self.assertFalse(blank["first"])

    def test_key_and_screen_must_agree(self):
        for key, copied in (("p", False), ("w", True)):
            with self.assertRaisesRegex(ValueError, "visible copy"):
                self.example("p", [key, None, None, None], copied)
