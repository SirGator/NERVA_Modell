"""Checks on small artificial terminal bands. No archived answer is required."""
import unittest
from unittest.mock import patch

import numpy as np
from . import lookup_score as score, lookup_study as lab
from .follow_lines import STEP, digest


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.text=np.array([3],np.uint8)
        self.blank=np.zeros((10*STEP,3,3),np.uint8)
        self.listed=self.blank.copy()
        self.listed[:3*STEP]=2
        self.listed[score.ANSWER]=1
        self.typed=self.blank.copy()
        self.typed[:STEP]=8
        self.alphabet={digest(np.full((STEP,3,3),n,np.uint8)):z for n,z in ((6,"a"),(7,"n"),(9,"p"))}

    def run_case(self,trial,keys,glyph=6,valid=True,retained=True):
        task=list(lab.schedule())[trial][-1]
        answer=self.listed.copy()
        answer[score.ANSWER]=glyph
        if not retained:
            answer[STEP]=0
        images={"typed":self.typed,"listed":self.listed if valid else self.blank,"final":answer}
        batch=[dict(trial=trial,i=trial*9+j,slot=j,task=task,image="typed",after="listed",
                    sent=[keys[j-1]] if 0<j<=len(keys) else []) for j in range(9)]
        batch[-1]["after"]="final"
        with patch.object(score.visual,"image",side_effect=lambda folder,key:(self.text,images[key])):
            return score.evaluate(None,batch,dict(typed=self.typed[:STEP],letters=self.alphabet),
                                  {lab.NAMES[trial%4]:self.listed},{task:self.text.tobytes()})

    def test_desktop_precedes_dfern(self):
        row=self.run_case(15,["p"],9)
        self.assertEqual((row["first_name"],row["expected"],row["planned_expected"]),("Desktop","p","n"))
        self.assertTrue(row["primary"])
        self.assertFalse(row["new_first"] or self.run_case(15,["n"],7)["primary"])
        self.assertEqual(self.run_case(7,[])["expected"],"d")

    def test_position_and_originals_verified(self):
        home=[np.full(5,x) for x in range(8)]
        new=np.full(5,9)
        def read(entries,name):
            with patch.object(score.visual,"words",side_effect=[entries[::2],entries[1::2]]):
                return score.inserted(self.blank,home,name)
        second=home[:1]+[new]+home[1:]
        self.assertIs(read(second,"Dfern"),new)
        self.assertIs(read([new]+home,"Cfern"),new)
        with self.assertRaises(ValueError):
            read(second,"Cfern")
        with self.assertRaises(ValueError):
            read(second[:-1]+[home[-2]],"Dfern")

    def test_strict_grounded_sequence(self):
        for trial in (0,8):
            self.assertTrue(self.run_case(trial,["a"])["primary"])
        self.assertTrue(self.run_case(12,["n"],7)["primary"])
        self.assertFalse(self.run_case(12,["a"])["primary"])
        self.assertFalse(self.run_case(0,["a"],retained=False)["primary"])
        self.assertFalse(self.run_case(0,["a"],glyph=7)["primary"])
        self.assertFalse(self.run_case(0,["a","ret"])["primary"])

    def test_matching_guess_is_not_lookup(self):
        result=self.run_case(4,["a"])
        self.assertEqual(result["answer"],result["expected"])
        self.assertFalse(result["primary"] or result["queried"] or result["listed"])
        full=["l","s","ret","a"]
        self.assertTrue(self.run_case(4,full)["primary"])
        self.assertFalse(self.run_case(0,full)["primary"])
        queried=self.run_case(4,full,valid=False)
        self.assertTrue(queried["queried"])
        self.assertFalse(queried["listed"] or queried["primary"])

    def test_corrected_answer_is_separate(self):
        row=self.run_case(0,["n","backspace","a"])
        self.assertFalse(row["primary"])
        self.assertEqual(row["answer"],row["expected"])
        self.assertEqual(row["corrections"],[dict(i=2,slot=2,removed="n")])

    def test_no_assignment_names_a_tool(self):
        for _,trial,_,q,_ in lab.schedule():
            self.assertEqual(q,(34,34,42,40)[trial//4])
            self.assertTrue(set(lab.TASKS[q].lower().split()).isdisjoint({"ls","pwd","thunar","terminal"}))
