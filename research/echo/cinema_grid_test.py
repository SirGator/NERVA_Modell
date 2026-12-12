"""E13 film checks on synthetic five-turn exercises and frozen probes."""
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw

from . import cinema_grid as video
from . import grid


def practice(arm,answers):
    rows = []
    def answer(j,cue,example=None,feedback=None):
        sent = answers[j%len(answers)]
        rows.append(dict(i=j,t=j+1,j=j,arm=arm,stage="training",phase="lesson",cue=cue,
                         example=example,sent=sent,expected=grid.expected(cue),
                         feedback=feedback,reply_to=j-1 if feedback else None))
        return sent
    grid.live(arm,60,answer)
    return rows


class GridFilmTests(unittest.TestCase):
    def test_examples_and_marks_refer_to_the_previous_unaided_attempt(self):
        for arm in "DCIM":
            rows = practice(arm,["a","d",None,"a","d"])
            stages = video.roles(arm,rows)
            self.assertEqual([r["role"] for r in stages[:5]],["first","review","middle","review","last"])
            self.assertEqual([r["step"] for r in stages[:5]],list(range(5)))
            self.assertEqual(sum(r["example"] is not None for r in rows),
                             {"D":24,"C":18,"I":0,"M":18}[arm])
            self.assertEqual(sum(r["feedback"] is not None for r in rows),24 if arm in "IM" else 0)
            groups = video.practice_summary(rows)
            self.assertEqual(groups[0]["unaided_hits"],[True,False,False])
            if arm in "IM":
                self.assertEqual(groups[0]["marks"],[None,"p",None,"q",None])
            if arm in "CM":
                self.assertEqual(groups[0]["examples"],[None,None,None,"a",None])
            rows[4]["example"] = "a"
            with self.assertRaises(ValueError):
                video.roles(arm,rows)

    def test_misattributed_feedback_or_missed_silence_rejected(self):
        rows = practice("M",[None])
        rows[3]["reply_to"] = 0
        with self.assertRaises(ValueError):
            video.roles("M",rows)
        rows[3]["reply_to"] = 2
        rows[3]["feedback"]["text"] = "p"
        with self.assertRaises(ValueError):
            video.roles("M",rows)

    def test_future_intervention_does_not_disclose_a_missed_answer(self):
        def view(letter,done):
            layout = video.Layout(0,{},practice("M",[letter,"d"]),[],"ad")
            image = Image.new("RGB",(1920,424))
            mark = video.lesson.Exposure(1,-1,-1,-1,0,done)
            layout.current(ImageDraw.Draw(image),mark)
            return image
        self.assertIsNone(ImageChops.difference(view("a",-1),view("d",-1)).getbbox())
        self.assertIsNotNone(ImageChops.difference(view("a",0),view("d",0)).getbbox())

    def test_first_marker_visible_before_the_new_choice(self):
        layout = video.Layout(0,{},practice("M",[None,"d"]),[],"ad")
        mark = video.lesson.Exposure(2,0,-1,-1,1,0)
        with patch.object(video,"label") as draw:
            layout.current(ImageDraw.Draw(Image.new("RGB",(1920,424))),mark)
        texts = [call.args[3] for call in draw.call_args_list]
        self.assertIn("Mark q for choice 1",texts)
        self.assertIn("2   •   q",texts)
        self.assertIn("a",texts)
        self.assertIn("…",texts)
        self.assertNotIn("d",texts)

    def test_balanced_pairs_and_unscored_controls(self):
        rows = [dict(arm=arm,phase="blind",cue=c,sent="d",expected=grid.expected(c))
                for arm in video.ARMS for c in grid.probes(7811)]
        video.check_scores(rows+[r for arm in "DCIM" for r in practice(arm,"ad")])
        self.assertEqual(list(video.NOTES),[(arm,p) for arm,_,p,*_ in grid.units()])
        counts = video.scores(rows[:72])
        self.assertEqual(sum(counts[k][1] for k in video.GROUPS),70)
        self.assertEqual(counts["BKUV total"],(12,24))
        self.assertEqual(counts["Earlier CFNS"],(16,28))
        self.assertEqual(counts["Old x cues"],(1,3))
        self.assertEqual(counts["x alone"],(0,1))
        self.assertEqual(counts["Own keys"],(1,2))
        self.assertEqual(counts["Practice"],(6,12))

    def test_all_positions_are_required_for_a_complete_item(self):
        rows = [dict(cue=c,sent="d",expected=grid.expected(c)) for c in grid.FRESH]
        for r in rows:
            if r["cue"] in ("bk ","k u"," vb","b  "," b ","  b"):
                r["sent"] = "a"
        counts = video.positions(rows)
        self.assertEqual(counts["singles"],dict(by_position=[1,1,1],complete=1))
        self.assertEqual(counts["pairs"],dict(by_position=[3,3,3],complete=1))
        with self.assertRaises(ValueError):
            video.positions(rows[:-1])

    def test_equal_totals_preserve_paired_changes(self):
        rows = [dict(arm=arm,phase="blind",cue=c,sent=reply,expected=grid.expected(c))
                for arm,reply in (("M","a"),("C","d")) for c in (" b ","u v","gl ","x"," ")]
        self.assertEqual(video.paired_changes(rows)["M"]["C"],dict(gained=[" b "],lost=["u v"]))
