import unittest
from unittest.mock import Mock, patch

from .cursor import ARMS, GLYPHS, ProbeScreen, expected, probes, units
from .tutor import safe_text


class CursorTests(unittest.TestCase):
    def test_blind_only_equal_pairs_and_unscored_controls(self):
        for seed in (7811,7813):
            display = probes(seed)
            self.assertEqual(len(set(display)),26)
            self.assertEqual([s for s in display if expected(s) is None], [s for s in display if not s.strip()])
            for c in GLYPHS:
                self.assertEqual([expected(s) for s in (c,c+" "," "+c,c*2)],list("aaad"))
        self.assertEqual(list(units()),[(a,"immediate","blind",26,a,None) for a in ARMS])

    @patch("echo.cursor.time.sleep")
    def test_space_is_only_permitted_in_registered_probe(self,sleep):
        screen = Mock()
        for bad in ("","  x","x\n","a ","xx ","x;"):
            with self.assertRaises(ValueError):
                ProbeScreen.write_cue(screen,bad)
        self.assertFalse(safe_text(" x"))
        ProbeScreen.write_cue(screen," x")
        self.assertEqual([c.args[0] for c in screen.device.tap.call_args_list],[["spc"],["x"]])
