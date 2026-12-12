"""E13. Only the displayed marker and optionally the appended example may differ."""
from types import SimpleNamespace
import unittest

from . import grid_trials as check
from .grid_audit_test import record


class Trials(unittest.TestCase):
    def test_equal_candidates_and_unaided_second_step(self):
        rows = record("M",["a"]*60)
        for j in (1,3,6,8):
            row,retry = check.pair_at(rows,j)
            self.assertEqual(row["cue"],retry["cue"])
            options = check.conditions(row)
            self.assertEqual(len(options),3 if j<5 else 6)
            self.assertIn((row["feedback"]["text"],row["example"]),options)
            self.assertEqual({key for key,ex in options if ex is None},{"p","q",""})
        rows[7]["feedback"] = rows[6]["feedback"]
        for j in (0,2,4,6,59,61):
            with self.assertRaises(ValueError):
                check.pair_at(rows,j)

    def test_compare_marks_without_changing_the_example(self):
        variants = []
        for ex in ("d",None):
            for mark in ("p","q",""):
                now = "d" if ex and mark=="q" else "a"
                later = "d" if ex and mark=="p" else "a"
                variants.append(dict(marker=mark,example=ex,choices=[
                    dict(sent=now,drive=[now]),dict(sent=later,drive=[later])]))
        row = dict(cue="gl ",shown="q",example="d",variants=variants)
        result = check.summary([row])
        self.assertEqual(result["swap"]["immediate"],dict(drives=1,choices=1,helps=1,harms=0))
        self.assertEqual(result["swap"]["retry"],dict(drives=1,choices=1,helps=0,harms=1))
        self.assertEqual(result["omit_example"]["retry"]["choices"],0)
        self.assertEqual(result["blank"]["immediate"]["helps"],1)
        self.assertEqual(check.contrast([dict(row,example=None)],"omit_example")["count"],0)
        with self.assertRaises(ValueError):
            check.summary([dict(row,variants=variants[:-1])])

    def test_consequence_must_follow_current_choice(self):
        texts = {s:str(i) for i,s in enumerate(("","q","gl ","gl d","a","d"))}
        rec = SimpleNamespace(table="da",templates={"a":"4","d":"5"},files={s:s for s in texts.values()})
        def decide(*keys):
            self.assertEqual(keys,("0","1","2","3"))
            return dict(choice=1)
        def observe(key):
            self.assertEqual(key,"4")
            return dict(choice=1)
        r = check.packet(rec,texts,decide,observe,"gl ","q","d")
        self.assertEqual(r["sent"],"a")
        original = dict(r,feedback=dict(text="q",source="environment",selection="rule",kind="marker",model=None))
        check.exact(original,r)
        with self.assertRaises(ValueError):
            check.exact(original,dict(r,sent="d"))
