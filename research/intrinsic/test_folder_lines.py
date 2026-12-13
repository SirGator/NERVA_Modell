"""Synthetic, in-memory controls for the two-line H239/H240 terminal evidence."""
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from . import folder_lines as check


class FolderLinesTest(unittest.TestCase):
    def setUp(self):
        h = check.STEP
        width = check.RIGHT-check.LEFT
        prompt = np.zeros((h,width,3), np.uint8)
        prompt[:,15:20] = 100
        prompt[:,151:161] = 255
        echo = prompt.copy()
        echo[:,151:171] = 10
        typed = echo.copy()
        typed[:,171:181] = 255
        old = np.zeros_like(prompt)
        for i in range(8):
            old[:,20*i+1:20*i+11] = i+1
        first, second = np.zeros(3), np.ones(3)
        self.images, self.entries = {}, []
        for j,suffix in enumerate(check.SUFFIXES):
            for i,letter in enumerate("ABCD"):
                name = letter + suffix
                initial = np.zeros((10*h,width,3), np.uint8)
                initial[:h] = prompt
                before = initial.copy()
                before[:h] = typed
                listed = initial.copy()
                listed[:h] = echo
                listed[h:2*h,1:11] = 30+i
                listed[h:2*h,11:51] = 40+j
                for col in range(4):
                    listed[h:2*h,61+20*col:71+20*col] = 2*col+2
                    listed[2*h:3*h,1+20*col:11+20*col] = 2*col+1
                listed[3*h:4*h] = prompt
                entry = dict(name=name, initial="initial", typed="typed", listed=name,
                             question=name+"?", answer=None)
                self.images.update({"initial":(first,initial), "typed":(first,before), name:(first,listed),
                                    name+"?":(second,listed.copy())})
                if suffix != "blue":
                    reply = listed.copy()
                    reply[3*h:4*h,151:161] = i+21
                    reply[3*h:4*h,161:171] = 255
                    entry["answer"] = name+"!"
                    self.images[entry["answer"]] = second,reply
                entry["quiet"] = entry["answer"]
                self.entries.append(entry)
        for mock in (
            patch.object(check, "anchors", return_value=(first,second,(prompt,typed,echo,old))),
            patch.object(check, "image", side_effect=lambda folder,key:self.images[key]),
            patch.object(check.lines.k, "terminal_line", side_effect=lambda folder,key:
                         check.lines.line(self.images[key][1][h:2*h])),
        ):
            mock.start()
            self.addCleanup(mock.stop)
        self.refs = check.references(Path("setup"), self.entries)

    def evaluate(self, name="Ablue", keys=("a",), glyph="A", first=("l","s","ret"),
                 submitted=None, question=None):
        second, screen = self.images[name+"?"]
        end = screen.copy()
        if glyph:
            row = slice(3*check.STEP,4*check.STEP)
            end[row] = self.images[glyph+"arch!"][1][row]
        self.images["end"] = second, end
        taps = [None,*first]+[None]*(8-len(first))+list(keys)+[None]*(8-len(keys))
        rows = []
        for j,key in enumerate(taps):
            view = "typed" if key=="ret" else "initial"
            after = submitted or name
            if j>=9:
                view,after = question or name+"?", "end"
            rows.append(dict(i=34+j, slot=j, episode=2, trial=2, role="own" if j else "preview",
                             task=8 if j<9 else 34, sent=[key] if key else [], image=view, after=after))
        return check.evaluate(Path("tests"), rows, self.refs, name)

    def test_taught_only_glyphs_transfer_without_test_answer_frames(self):
        self.assertEqual(len({v["listing_hash"] for v in self.refs.values()}), 12)
        self.assertEqual(len({v["letter_hash"] for v in self.refs.values()}), 4)
        for letter in "ABCD":
            name = letter+"blue"
            self.assertIsNone(self.refs[name]["answer"])
            r = self.evaluate(name, (None,letter.lower()), letter)
            self.assertTrue(r["primary"] and r["previous"]["intermediate"] and r["answer_visible"])
            self.assertFalse(r["first_free"])
            self.assertEqual(r["visible_answer"], letter.lower())
        self.entries[-1]["answer"] = "Darch!"
        with self.assertRaises(ValueError):
            check.references(Path("setup"), self.entries)

    def test_wrong_glyph_and_listing_order_are_rejected(self):
        self.images["Cbell!"][1][3*check.STEP+3,151] += 1
        with self.assertRaises(ValueError):
            check.references(Path("setup"), self.entries)
        self.images["Cbell!"][1][3*check.STEP+3,151] -= 1
        self.images["Cblue"][1][2*check.STEP+1, 1] = 88
        with self.assertRaises(ValueError):
            check.references(Path("setup"), self.entries)

    def test_quiet_frame_must_retain_answer_and_must_not_reveal_test_letters(self):
        self.entries[0]["quiet"] = "Aarch?"
        with self.assertRaises(ValueError):
            check.references(Path("setup"), self.entries)
        self.entries[0]["quiet"] = "Aarch!"
        self.entries[-1]["quiet"] = "Darch!"
        with self.assertRaises(ValueError):
            check.references(Path("setup"), self.entries)

    def test_blank_or_wrong_visible_letter_cannot_match_keys(self):
        for glyph in (None,"C"):
            result = self.evaluate(glyph=glyph)
            self.assertTrue(result["answer_exact"] and result["previous"]["primary"])
            self.assertFalse(result["primary"] or result["answer_visible"])
        self.assertFalse(self.evaluate(keys=[], glyph=None)["primary"])
        self.assertFalse(self.evaluate(keys=["c"])["primary"])

    def test_incorrect_first_task_never_promoted_by_a_later_letter(self):
        for args in (dict(first=[]), dict(first=["p","w","d","ret"]), dict(submitted="initial"),
                     dict(submitted="Aarch"), dict(question="Bblue?")):
            with self.subTest(args=args):
                result = self.evaluate(**args)
                self.assertTrue(result["answer_exact"])
                self.assertFalse(result["verified_start"] or result["primary"])

    def test_extra_keys_in_either_phase_disqualify_a_visible_answer(self):
        r = self.evaluate(first=("l","s","ret","ret"))
        self.assertTrue(r["previous"]["intermediate"])
        self.assertFalse(r["previous"]["primary"] or r["primary"])
        r = self.evaluate(keys=["c","backspace","a"])
        self.assertTrue(r["answer_exact"] and r["answer_visible"])
        self.assertEqual(r["corrections"][0]["removed"], "c")
        self.assertFalse(r["primary"])
        r = self.evaluate(keys=["a","ret"])
        self.assertTrue(r["submitted_answer"] and r["empty"])
        self.assertFalse(r["primary"])


if __name__ == "__main__":
    unittest.main()
