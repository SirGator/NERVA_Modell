"""E9e. The tutor sees only displayed replies. Check the last partial group explicitly."""
from unittest import TestCase

from . import mixed, repeat


def walk(arm,count,answer):
    rows = []
    tutor = repeat.RepeatTutor(arm)
    def perform(j,cue,example=None,feedback=None):
        reply = answer(j,cue,example)
        rows.append(dict(j=j,cue=cue,example=example,feedback=feedback,sent=reply))
        return reply
    tutor.learn(count,perform)
    return rows,tutor


class RepeatTest(TestCase):
    def test_examples_are_not_independent_success(self):
        for arm in repeat.ARMS:
            rows,tutor = walk(arm,100,lambda _,cue,example:example or "d")
            self.assertEqual(tutor.dose,{"x ":1 if arm=="R" else 8," x":1 if arm=="R" else 8,"xx":1})
            self.assertEqual(rows[1]["example"],"a")
            self.assertIsNone(rows[2]["example"])
            self.assertEqual(rows[3]["cue"],"xx")
            self.assertIsNone(rows[3]["feedback"])
            self.assertEqual(rows[4]["cue"]," x")
            self.assertEqual(rows[6]["example"],None)

    def test_marker_tracks_reply_not_target(self):
        for arm in repeat.ARMS:
            rows,_ = walk(arm,3,lambda j,cue,example: example)
            if arm=="N":
                self.assertTrue(all(r["feedback"] is None for r in rows))
            else:
                code = "".join(r["feedback"]["text"] for r in rows[1:])
                self.assertEqual(code,"pq" if arm=="Q" else "qp")

    def test_budget_and_reset(self):
        for budget in range(1,60):
            rows,_ = walk("P",budget,lambda j,cue,ex:None)
            self.assertEqual([r["j"] for r in rows],list(range(budget)))
            self.assertIsNone(rows[-1]["example"])
        _,tutor = walk("P",9,lambda j,cue,ex:"a" if j==8 else ex or "d")
        self.assertEqual(tutor.dose,{"x ":1," x":2,"xx":1})

    def test_success_skips_teacher(self):
        for arm in repeat.ARMS:
            rows,_ = walk(arm,48,lambda j,cue,ex:mixed.expected(cue))
            self.assertEqual([r["cue"] for r in rows],list(repeat.CYCLE)*12)
            self.assertTrue(all(r["feedback"] is None and r["example"] is None for r in rows))
        self.assertEqual(sum(block[3] for block in repeat.units()),416)


class CompletedImageTest(TestCase):
    def screen(self,folder):
        from pathlib import Path
        screen = object.__new__(repeat.SettledScreen)
        screen.folder = Path(folder)
        screen.references = {"x ":"complete","x":"partial"}
        screen.display = "x "
        return screen

    def test_wait_for_space_and_record_partial_frame(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import json
        with TemporaryDirectory() as name,patch.object(repeat.mixed.MixedScreen,"grab") as read, \
                patch.object(repeat.time,"sleep") as pause:
            screen = self.screen(name)
            read.side_effect = [("a",101,"partial"),("b",110,"complete")]
            self.assertEqual(screen.grab("cue"),("b",110,"complete"))
            pause.assert_called_once_with(.075)
            rejected = json.loads((screen.folder/"incomplete.jsonl").read_text())
            self.assertEqual(rejected,dict(field="cue",t=101,frame="partial",expected="complete"))

    def test_no_fallback_to_stale_screen(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with TemporaryDirectory() as name,patch.object(repeat.mixed.MixedScreen,"grab") as read, \
                patch.object(repeat.time,"sleep"):
            screen = self.screen(name)
            read.return_value = ("path",101,"partial")
            with self.assertRaises(ValueError):
                screen.grab("cue")
            self.assertEqual(read.call_count,12)
