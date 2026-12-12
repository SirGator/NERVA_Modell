"""E13. Exercise and marker checks are independent of the teacher implementation."""
from copy import deepcopy
import random
import unittest

from . import grid, grid_audit as check


def record(arm,answers):
    rows = []
    def perform(j,cue,example=None,feedback=None):
        rows.append(dict(cue=cue,example=example,feedback=feedback,sent=answers[j]))
        return answers[j]
    grid.practice(arm,60,perform)
    return rows


class GridAudit(unittest.TestCase):
    def test_schedule_with_silence(self):
        for seed in range(40):
            answers = random.Random(seed).choices(["a","d",None],k=60)
            for key in "DCIMNQS":
                history = record(key,answers)
                self.assertEqual(check.examples(key,history),sum(r["example"] is not None for r in history))
        for seed in (7811,7813):
            self.assertEqual(check.probes(seed),grid.probes(seed))
        self.assertEqual(list(check.blocks()),list(grid.units()))

    def test_reject_early_aid_wrong_previous_answer_and_swapped_replies(self):
        rows = record("M",["a"]*60)
        for i,k,v in [(0,"sent","d"),(1,"example","a"),(3,"feedback",None),(4,"feedback",rows[1]["feedback"]),
                      (5,"cue"," gl"),(6,"example",None),(7,"example","d"),(59,"feedback",rows[58]["feedback"])]:
            altered = deepcopy(rows)
            altered[i][k] = v
            with self.assertRaises(ValueError):
                check.examples("M",altered)
        for arm in "DCIQSN":
            with self.assertRaises(ValueError):
                check.examples(arm,rows)

    def test_markers_are_visible_and_checked_before_cue(self):
        known = {"":"blank","a":"answer"}
        row = dict(cue="g  ",example="a",sent="a",feedback={"text":"q"},
                   before="blank",after="marker",stimulus="cue",demonstration="example",answer="answer",
                   t=0,input_end=3,shown=6,shown_demo=9)
        samples = [dict(cue=cue,samples=[[i+j,frame] for j in (1,2,3)]) for i,cue,frame in
                   [(0,"q","marker"),(3,"g  ","cue"),(6,"g  a","example")]]
        result = check.prior.confirm(samples,[row],known,markers=True)
        self.assertEqual(result["q"],"marker")
        self.assertEqual(len(result),5)
        with self.assertRaises(ValueError):
            check.prior.confirm(samples,[row],known)
        for altered in [dict(row,input_end=2),dict(row,after="blank"),dict(row,feedback=None)]:
            with self.assertRaises(ValueError):
                check.prior.confirm(samples,[altered],known,markers=True)
        samples[0]["samples"][1][1] = "changed"
        with self.assertRaises(ValueError):
            check.prior.confirm(samples,[row],known,markers=True)
