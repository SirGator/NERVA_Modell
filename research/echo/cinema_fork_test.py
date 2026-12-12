"""Independent checks for E15 film roles, branch timing and balanced comparisons."""
from pathlib import Path
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw

from . import cinema_fork as video
from . import fork


def schedule(first_a="d",first_b="d"):
    rows = []
    partner = fork.Partner()
    for arm,stage,phase,n,parent,child in fork.units():
        def perform(j,cue=None,example=None,feedback=None):
            i = len(rows)
            key = {"a":first_a,"b":first_b}.get(arm,"a")
            sent = "d" if phase=="blind" else key
            if phase=="blind" and arm=="AB":
                sent = "a"
            when = 450000 if fork.LAGS.get(arm) else 150000
            rows.append(dict(i=i,t=i+1,j=j,arm=arm,stage=stage,phase=phase,cue=cue,
                             example=example,sent=sent,expected=fork.expected(cue),
                             answer="image",net=dict(spikes=[]),shown=10,
                             shown_demo=10+(when if example else 0),feedback=feedback))
            return sent
        if phase=="lesson":
            partner.practice(arm,n,perform)
        elif phase=="blind":
            for j,cue in enumerate(fork.probes(7811)):
                perform(j,cue)
        else:
            for j in range(n):
                perform(j)
    return rows


def task(rows,arm):
    row, = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
    return row


class ForkFilmTests(unittest.TestCase):
    def test_all_branches_and_frozen_parents(self):
        rows = schedule()
        self.assertEqual(len(rows),858)
        self.assertEqual(list(video.NOTES),list(video.ARMS))
        video.check_scores(rows)
        plan = video.roles(rows)
        i = 0
        for arm,stage,phase,n,parent,child in fork.units():
            self.assertTrue(all(plan[j]["parent"]==parent for j in range(i,i+n)))
            i += n
        self.assertEqual({k for k,v in fork.LAGS.items() if v},video.DIRECT)

    def test_conditional_repeats_refer_only_to_their_own_first_visible_answer(self):
        for a,b,u,v in (("d","d","a",None),("a","a",None,"d"),(None,None,"a","d")):
            rows = schedule(a,b)
            plan = video.roles(rows)
            for arm,origin,expected in (("U","a",u),("V","b",v)):
                repeat = task(rows,arm)
                self.assertEqual(repeat["example"],expected)
                self.assertEqual(plan[repeat["i"]]["first_index"],task(rows,origin)["i"])
        task(rows,"V")["example"] = None
        with self.assertRaises(ValueError):
            video.roles(rows)

    def test_wrong_help_on_a_crossed_branch_is_rejected(self):
        for arm in fork.CROSS:
            rows = schedule()
            row = task(rows,arm)
            row["example"] = None if row["example"] else row["expected"]
            with self.assertRaises(ValueError):
                video.roles(rows)

    def test_later_help_does_not_disclose_a_missed_answer(self):
        def view(letter,done):
            rows = schedule(letter)
            layout = video.Layout(0,{},rows,[],"ad")
            image = Image.new("RGB",(1920,424))
            i = task(rows,"a")["i"]
            mark = video.lesson.Exposure(i+1,i-1,-1,-1,i,i if done else i-1)
            layout.current(ImageDraw.Draw(image),mark)
            return image
        self.assertIsNone(ImageChops.difference(view("a",False),view("d",False)).getbbox())
        self.assertIsNotNone(ImageChops.difference(view("a",True),view("d",True)).getbbox())

    def test_conditional_and_scheduled_examples_have_independent_capture_intervals(self):
        rows = schedule(None)
        layout = video.Layout(0,{},rows,[],"ad")
        for arm,gap in (("U",150),("A",450)):
            i = task(rows,arm)["i"]
            mark = video.lesson.Exposure(i+1,i-1,-1,-1,i,i-1)
            with patch.object(video,"label") as draw:
                layout.current(ImageDraw.Draw(Image.new("RGB",(1920,424))),mark)
            texts = [call.args[3] for call in draw.call_args_list]
            self.assertIn(f"Guest capture gap   •   {gap}.0 ms",texts)
            self.assertIn("Model   •   Cue +300   •   Example +600   •   Read +620 µs",texts)
            self.assertIn("…",texts)
            if arm=="U":
                self.assertIn("Choice in a   •   Silent",texts)

    def test_equal_balanced_scores_preserve_distinct_hits_and_losses(self):
        rows = schedule()
        plan = video.paired_changes(rows)["BA"]["AB"]
        self.assertEqual((len(plan["gained"]),len(plan["lost"])),(24,12))
        for arm,total in (("AB",12),("BA",24)):
            blind = [r for r in rows if r["phase"]=="blind" and r["arm"]==arm]
            counts = video.scores(blind)
            self.assertEqual(sum(counts[k][1] for k in video.GROUPS),44)
            self.assertEqual(counts["All new"],(total,36))
            self.assertEqual(counts["One + same"],(12,24))
            self.assertEqual(counts["One + mixed"],(12,24))
            self.assertEqual(video.prior.balanced(counts),dict(equal=12,mixed=12,total=24,above_both=False))
            self.assertEqual(video.positions(blind)["singles"]["complete"],4 if arm=="AB" else 0)

    def test_metadata_keeps_learning_separate_from_frozen_answers(self):
        rows = schedule("d","d")
        frames = [video.lesson.Exposure(r["i"],-1,-1,-1,r["i"],r["i"]) for r in rows for _ in range(9)]
        with patch.object(Path,"write_text"),patch.object(video.film,"write") as write:
            editions = video.editions(Path("."),frames,rows,dict(layout="normal",seed=7811),10,1.5)
        report = write.call_args_list[0].args[1]
        activity = write.call_args_list[1].args[1]
        self.assertEqual(len(activity),858)
        self.assertEqual(report["U"]["repeat"],dict(first="d",example="a",second="a",target="a",
                                                  blind="d",control="aa",control_blind="d"))
        self.assertEqual(activity[task(rows,"U")["i"]]["host_gap_us"],150000)
        for report in editions:
            self.assertLess(len(report["description"]),5000)
            self.assertIn("BA minus AB was +0 points.",report["description"])
            self.assertIn("BA gained 24 correct replies against AB and lost 12.",report["description"])
