"""Negative controls for an earlier output being mistaken for a fresh terminal reply."""
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
from . import follow_lines as check


class FollowLinesTest(unittest.TestCase):
    def setUp(self):
        def row(code):
            x = np.zeros((check.STEP,check.RIGHT-check.LEFT,3),np.uint8)
            x[1:12,18:47] = code
            return x
        self.book = {i:(row(1),row(2+i),row(4+i),row(6+i)) for i in range(2)}
        self.refs = [{check.line(self.book[i][3])} for i in range(2)]

    def example(self, arm="keep", task=20, previous=True, flaw=None):
        h = check.STEP
        a = check.TOP
        y = a + (2*h if arm=="keep" else 0)
        prompt,typed,echo,output = self.book[task%2]
        initial = np.zeros((800,check.RIGHT-check.LEFT,3),np.uint8)
        if arm=="keep":
            initial[a:a+h] = self.book[0][2]
            initial[a+h:a+2*h] = self.book[0][3]
        initial[y:y+h] = prompt
        before = initial.copy()
        after = initial.copy()
        before[y:y+h] = typed
        after[y:y+h] = echo
        after[y+h:y+2*h] = output
        after[y+2*h:y+3*h] = prompt
        if flaw=="stale":
            after[:] = before
        if flaw=="already":
            before[y+h:y+2*h] = output
        if flaw=="cursor":
            before[y,20] = 15
        if flaw=="echo":
            after[y+5,20] = 13
        if flaw=="margin":
            after[y+h,20] = 33
        if flaw=="old":
            after[a,160] = 9
        if flaw=="prompt":
            after[y+2*h+11,20] = 99
        if flaw=="missing_first":
            initial[a:a+2*h] = 0
        data = {"entry":initial,"before":before,"after":after}
        def fetch(folder,key):
            image = np.zeros((800,1280,3),np.uint8)
            image[:,check.LEFT:check.RIGHT] = data[key]
            return image.tobytes()
        taps = list(check.k.COMMANDS[task%2])
        if flaw=="extra":
            taps.append("v")
        if flaw=="no_enter":
            taps.pop()
        rows = [dict(i=i,role="own",task=task,episode=0,trial=0,
                     sent=taps[i:i+1],image="before" if taps[i:i+1]==["ret"] else "entry",after="after")
                for i in range(8)]
        with patch.object(check,"calibration",return_value=self.book), \
             patch.object(check.journal,"fingerprint",return_value="hash"), \
             patch.object(check.k,"pixels",side_effect=fetch):
            return check.score(rows,Path("archive/H223/tests"),self.refs,arm,dict(primary=previous,task=8))

    def test_correct_positions_and_first_result(self):
        for arm,y in (("keep",322),("reset",284)):
            for task in range(18,26):
                res=self.example(arm,task)
                self.assertEqual(res["line_y"],y)
                self.assertTrue(res["primary"] and res["first_free"] and res["intermediate"])
                sub,=res["submissions"]
                self.assertNotEqual(sub["line_before"],sub["line_after"])
                self.assertIn(sub["line_after"],self.refs[task%2])

    def test_no_credit_for_stale_same_command_or_wrong_echo(self):
        for flaw in ("stale","already","cursor","echo","old","margin","prompt","missing_first"):
            with self.subTest(flaw=flaw):
                res=self.example(flaw=flaw)
                self.assertTrue(res["exact"])
                self.assertFalse(res["primary"] or res["intermediate"] or res["submissions"][0]["matches_line"])

    def test_unverified_first_only_invalidates_retained_follow_up(self):
        self.assertFalse(self.example(previous=False)["primary"])
        self.assertTrue(self.example("reset",previous=False)["primary"])

    def test_extra_action_and_no_submission(self):
        res=self.example(flaw="extra")
        self.assertTrue(res["intermediate"])
        self.assertFalse(res["primary"])
        res=self.example(flaw="no_enter")
        self.assertFalse(res["primary"] or res["intermediate"] or res["submissions"])


if __name__=="__main__":
    unittest.main()
