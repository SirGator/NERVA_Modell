"""E9f. Test instructional decisions without the model or any guest resources."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import mixed, stop


def exercise(arm,answer):
    rows = []
    def perform(j,cue,example=None,feedback=None):
        rows.append((j,cue,example,feedback))
        return answer(j,cue,example,feedback)
    count = stop.practice(arm,stop.BUDGET[arm],perform)
    assert count==len(rows)
    return rows


class StopTest(TestCase):
    def test_all_three_first_attempts_needed(self):
        def correct(j,cue,example,feedback):
            return mixed.expected(cue)
        for arm,count in (("S",3),("K",32),("L",48)):
            rows = exercise(arm,correct)
            self.assertEqual(len(rows),count)
            self.assertTrue(all(not ex and not fb for j,cue,ex,fb in rows))
        for failure in ("d",None):
            success = stop.Mastery()
            for cue in ("x ","xx"):
                self.assertFalse(success.first(cue,mixed.expected(cue)))
            self.assertFalse(success.first(" x",failure))
            for cue in ("xx","x ","xx"):
                self.assertFalse(success.first(cue,mixed.expected(cue)))
            self.assertTrue(success.first(" x","a"))
            with self.assertRaises(ValueError):
                success.first("hj","d")

    def test_aided_answers_never_count_and_do_not_leak_into_next_group(self):
        rows = exercise("S",lambda j,cue,ex,fb:mixed.expected(cue) if fb else None)
        self.assertEqual(len(rows),48)
        self.assertEqual([r[2] for r in rows[:4]],[None,"a",None,None])
        self.assertEqual([r[3]["text"] if r[3] else "" for r in rows[:4]],["","q","p",""])
        self.assertEqual(len(exercise("S",lambda j,cue,ex,fb:"d")),48)
        self.assertEqual(len(exercise("S",lambda j,cue,ex,fb:"a")),48)

    def test_identical_prefix(self):
        for miss in range(24):
            def answer(j,cue,ex,fb):
                return None if j<miss else mixed.expected(cue)
            short = exercise("S",answer)
            self.assertEqual(short,exercise("L",answer)[:len(short)])

    def test_unseen_tasks(self):
        self.assertEqual(len(set(stop.DISPLAYS)),84)
        fresh = set(stop.DISPLAYS)-set(mixed.DISPLAYS)
        self.assertEqual(len(fresh),28)
        self.assertTrue(all(set(c)<=set("hjrt ") for c in fresh))
        self.assertEqual(sum(stop.expected(c)=="d" for c in fresh),16)
        self.assertTrue(all(stop.expected(c)==mixed.expected(c) for c in mixed.DISPLAYS))
        self.assertEqual(sorted(stop.probes(7811)),sorted(stop.DISPLAYS))
        self.assertNotEqual(stop.probes(7811),stop.probes(7813))

    def test_unseen_image_must_be_stable_and_distinct(self):
        with TemporaryDirectory() as name,patch.object(stop.lesson.Screen,"grab") as read, \
                patch.object(stop.time,"sleep"):
            for keys in ("abc","aaa","bbb"):
                screen = object.__new__(stop.StableScreen)
                screen.folder = Path(name)
                screen.references = {"x":"a"}
                screen.display = "hj"
                read.side_effect = [(None,i,key) for i,key in enumerate(keys)]
                if keys=="bbb":
                    self.assertEqual(screen.grab("cue"),(None,2,"b"))
                    self.assertEqual(screen.references["hj"],"b")
                else:
                    with self.assertRaises(ValueError):
                        screen.grab("cue")
                    self.assertNotIn("hj",screen.references)
