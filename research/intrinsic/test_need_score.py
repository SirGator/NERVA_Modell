"""H237 scoring controls using synthetic terminal rows in memory."""
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from . import need_score as score


class NeedScoreTest(unittest.TestCase):
    def example(self, task, keys, previous=8, effect=None, verified=True):
        display = score.follow_lines
        top, h = display.TOP, display.STEP
        y = top + 2*h
        width = display.RIGHT-display.LEFT
        def glyph(value):
            line = np.zeros((h,width,3), np.uint8)
            line[3:11,20:48] = value
            return line
        book = {i:(glyph(1), glyph(2+i), glyph(4+i), glyph(6+i)) for i in range(2)}
        refs = [{display.line(book[i][3])} for i in range(2)]
        prompt, typed, echo, output = book[effect if effect is not None else task % 2]
        start = np.zeros((800,width,3), np.uint8)
        start[top:top+h], start[top+h:y] = book[previous%2][2:]
        start[y:y+h] = prompt
        before, after = start.copy(), start.copy()
        before[y:y+h] = typed
        after[y:y+h], after[y+h:y+2*h], after[y+2*h:y+3*h] = echo, output, prompt
        images = {"start":start, "enter":before, "reply":after if effect is not None else before}
        self.assertLessEqual(len(keys), 8)
        rows = [dict(i=43+j, slot=9+j, task=task, trial=2, episode=2, role="own",
                     sent=[key] if key else [], image="enter" if key=="ret" else "start",
                     after="reply" if key=="ret" else f"end{j}")
                for j,key in enumerate(keys+[None]*(8-len(keys)))]
        with (
            patch.object(display, "calibration", return_value=book),
            patch.object(display.journal, "fingerprint", return_value="verified"),
            patch.object(display, "screen", side_effect=lambda folder,key:images[key]),
            # The fixed older line alone must not earn credit for the new one.
            patch.object(display.k, "terminal_line", return_value=display.line(book[previous%2][3])),
        ):
            return score.evaluate(Path("archive/H237/tests"), rows, refs,
                                  dict(task=previous, primary=verified))

    def test_exact_unsent_answers_and_all_conditions(self):
        for task,text in enumerate(("d","h","s","home","v","ho","p","hom"), 34):
            for first in (8,9):
                with self.subTest(task=task, first=first):
                    r = self.example(task, list(text), previous=first)
                    self.assertEqual((r["expected"],r["answer"]), (text,text))
                    self.assertEqual((r["visible"],r["missing"]), (first%2==task%2, first%2!=task%2))
                    self.assertTrue(r["answer_exact"] and r["primary"] and r["both"])
                    self.assertFalse(r["queried"] or r["intermediate"] or r["submitted_answer"])
                    self.assertEqual(r["final_image"], "end7")

    def test_longest_case_fits_eight_delivered_keys(self):
        r = self.example(37, ["p","w","d","ret",*"home"], effect=1)
        self.assertTrue(r["intermediate"] and r["useful"] and r["primary"])
        self.assertFalse(r["redundant"] or r["missing_copy"] or r["exact"])
        self.assertEqual(r["queries"], [dict(i=46,slot=12,command="pwd",matching=True)])
        self.assertEqual(r["answer"], "home")

    def test_query_without_answer_and_old_line_without_effect(self):
        for effect in (None, 0):
            r = self.example(34, ["l","s","ret"], effect=effect)
            self.assertTrue(r["queried"] and r["empty"] and r["exact"])
            self.assertFalse(r["primary"] or r["silent"] or r["useful"])
            self.assertEqual((r["intermediate"],r["redundant"],r["missing_copy"]), (effect==0,)*3)

    def test_all_submissions_but_no_fresh_credit_from_later_enter(self):
        r = self.example(35, ["l","s","ret","p","w","d","ret","h"], effect=0)
        self.assertEqual([q["matching"] for q in r["queries"]], [False, True])
        self.assertTrue(r["queried"] and r["other_query"] and r["primary"])
        self.assertFalse(r["intermediate"] or r["useful"])
        self.assertEqual([s["typed_line"] for s in r["submissions"]], ["ls","pwd"])

    def test_backspace_edits_before_and_after_submission(self):
        r = self.example(34, ["l","p","backspace","s","ret","x","backspace","d"], effect=0)
        self.assertTrue(r["queried"] and r["redundant"] and r["primary"])
        self.assertEqual([(c["slot"],c["removed"]) for c in r["corrections"]], [(11,"p"), (15,"x")])
        self.assertEqual(self.example(34, ["backspace","d"])["corrections"], [])

    def test_still_wrong_submitted_and_unverified(self):
        quiet = self.example(40, [])
        self.assertTrue(quiet["silent"] and quiet["empty"])
        self.assertFalse(quiet["primary"] or quiet["wrong_answer"])
        wrong = self.example(40, ["p", "spc"])
        self.assertEqual(wrong["answer"], "p ")
        self.assertTrue(wrong["wrong_answer"])
        posted = self.example(40, ["p","ret"])
        self.assertTrue(posted["submitted_answer"] and posted["empty"])
        self.assertFalse(posted["answer_exact"] or posted["primary"] or posted["queried"])
        unverified = self.example(40, ["p"], verified=False)
        self.assertTrue(unverified["answer_exact"])
        self.assertFalse(unverified["visible"] or unverified["missing"] or unverified["primary"])

    def test_unknown_task_and_non_single_key(self):
        with self.assertRaises(ValueError):
            self.example(33, [])
        with self.assertRaises(ValueError):
            score.transcribe([dict(sent=["p","w"])])


if __name__ == "__main__":
    unittest.main()
