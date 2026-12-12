"""E12. Reconstruct the observed course with a separate counting rule and reject leaked examples."""
from copy import deepcopy
import random
import unittest

from . import weave, weave_audit as check


def record(arm,answers):
    rows = []
    def perform(j,cue,example=None):
        rows.append(dict(cue=cue,example=example,sent=answers[j],net={"step":j}))
        return answers[j]
    mask = weave.practice(arm,56,perform)
    return rows,list(mask)


class WeaveAudit(unittest.TestCase):
    def test_history_including_silence(self):
        for seed in range(80):
            answers = random.Random(seed).choices(["a","d",None],k=56)
            j,_ = record("J",answers)
            h,_ = record("H",answers)
            check.equal_material(j,h)
            for key in ("I","J","H","A","N"):
                rows,mask = record(key,answers)
                self.assertEqual(check.examples(key,rows),mask)

    def test_example_withheld_or_early(self):
        rows,_ = record("J",[None]*56)
        for pos in (0,7,8,47,48,55):
            bad = deepcopy(rows)
            bad[pos]["example"] = None if bad[pos]["example"] else "a"
            with self.assertRaises(ValueError):
                check.examples("J",bad)

    def test_changed_visible_first_or_midcourse_order(self):
        history,_ = record("H",["a"]*56)
        bad = deepcopy(history)
        bad[0]["sent"] = "d"
        with self.assertRaises(ValueError):
            check.examples("H",bad)
        with self.assertRaises(ValueError):
            check.equal_material(history,bad)
        bad = deepcopy(history)
        bad[30],bad[31] = bad[31],bad[30]
        with self.assertRaises(ValueError):
            check.examples("H",bad)
        with self.assertRaises(ValueError):
            check.choose(history[:7],weave.TRAIN,1)

    def test_known_assessments(self):
        for seed in (7811,7813):
            self.assertEqual(check.probes(seed),weave.probes(seed))
        self.assertEqual(list(check.blocks()),list(weave.units()))
