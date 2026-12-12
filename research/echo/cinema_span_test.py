"""Synthetic tests for the E14 timing and transfer films."""
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageColor, ImageDraw

from . import cinema_span as video
from . import span


def practice(arm,answers):
    rows = []
    def answer(j,cue,example=None,feedback=None):
        sent = answers[j%len(answers)]
        rows.append(dict(i=j,t=j+1,j=j,arm=arm,stage="training",phase="lesson",cue=cue,
                         example=example,sent=sent,expected=span.expected(cue),
                         shown=10,shown_demo=450010 if example else 10,feedback=feedback))
        return sent
    span.practice(arm,24,answer)
    return rows


class SpanFilmTests(unittest.TestCase):
    def test_examples_follow_the_first_unaided_choice_on_that_cue(self):
        for arm in "DLHN":
            rows = practice(arm,["a"])
            stages = video.roles(arm,rows)
            self.assertEqual([r["first_index"] for r in stages],[None]*12+list(range(12)))
            self.assertEqual(sum(r["role"]=="example" for r in stages),
                             {"D":24,"L":24,"H":6,"N":0}[arm])
        rows = practice("H",[None])
        self.assertEqual(sum(r["role"]=="example" for r in video.roles("H",rows)),12)
        rows[0]["sent"] = "a"
        with self.assertRaises(ValueError):
            video.roles("H",rows)

    def test_future_intervention_does_not_disclose_a_missed_answer(self):
        def view(letter,done):
            layout = video.Layout(0,{},practice("H",[letter]),[],"ad")
            image = Image.new("RGB",(1920,424))
            mark = video.lesson.Exposure(1,-1,-1,-1,0,done)
            layout.current(ImageDraw.Draw(image),mark)
            return image
        self.assertIsNone(ImageChops.difference(view("a",-1),view("d",-1)).getbbox())
        self.assertIsNotNone(ImageChops.difference(view("a",0),view("d",0)).getbbox())

    def test_second_visit_shows_previous_reply_before_the_new_one(self):
        layout = video.Layout(0,{},practice("H",[None]*12+["d"]),[],"ad")
        mark = video.lesson.Exposure(13,11,-1,-1,12,11)
        with patch.object(video,"label") as draw:
            layout.current(ImageDraw.Draw(Image.new("RGB",(1920,424))),mark)
        texts = [call.args[3] for call in draw.call_args_list]
        self.assertIn("First choice here   •   Silent",texts)
        self.assertIn("a",texts)
        self.assertIn("…",texts)
        self.assertNotIn("d",texts)
        self.assertIn("Guest capture gap   •   450.0 ms",texts)
        self.assertIn("Model   •   Cue +300   •   Example +600   •   Read +620 µs",texts)

    def test_spacing_only_changes_the_lesson_cue(self):
        for arm,phase,at in [("D","lesson",301),("L","lesson",1),("L","blind",301),("H","lesson",301)]:
            demo = phase=="lesson"
            views = [[],[1],[2] if demo else []]
            spikes = [[at,1]]+([[601,2]] if demo else [])
            net = dict(start=1,spikes=spikes,views=views,active=[1],consequence=[])
            row = dict(i=0,net=net,arm=arm,phase=phase,port=None,example="a" if demo else None)
            video.check_impulses(row,{1:[],2:[]})
            spikes[0][0] = 302-at
            with self.assertRaises(ValueError):
                video.check_impulses(row,{1:[],2:[]})

    def test_inclusive_readout_and_last_pixel(self):
        canvas = Image.new("RGB",(1920,1080))
        net = dict(start=1,end=50000,spikes=[(621,1156),(622,1157),(611,66691),(8011,66691)])
        row = dict(i=1,arm="N",phase="lesson",example=None,net=net)
        metric = video.metrics(row,canvas)
        self.assertEqual([metric[k] for k in ("active","both","by_readout","after_readout")],[3,1,2,2])
        self.assertEqual(canvas.getpixel((1624,474)),ImageColor.getrgb(video.LILAC))
        self.assertEqual(canvas.getpixel((1625,474)),ImageColor.getrgb(video.GOLD))
        self.assertEqual(canvas.getpixel((1879,729)),ImageColor.getrgb(video.WHITE))
        self.assertEqual(video.metrics(dict(row,phase="free"))["by_readout"],3)
        net["spikes"].append((10000,66692))
        with self.assertRaises(ValueError):
            video.metrics(row)

    def test_balanced_pairs_and_unscored_controls(self):
        for letter,total in (("a",12),("d",24)):
            rows = [dict(arm=arm,phase="blind",cue=c,sent=letter,expected=span.expected(c))
                    for arm in video.ARMS for c in span.probes(7811)]
            video.check_scores(rows+[r for arm in "DLHN" for r in practice(arm,"ad")])
            self.assertEqual(list(video.NOTES),[(arm,p) for arm,_,p,*_ in span.units()])
            counts = video.scores(rows[:80])
            self.assertEqual(sum(counts[k][1] for k in video.GROUPS),78)
            self.assertEqual(counts["All new"],(total,36))
            self.assertEqual(counts["Earlier BKUV"],(12,24))
            self.assertEqual(counts["Own keys"],(1,2))
            self.assertEqual(counts["Practice"],(6,12))
            self.assertEqual(video.balanced(counts),dict(equal=12,mixed=12,total=24,above_both=False))

    def test_all_positions_are_required_for_a_complete_item(self):
        rows = [dict(cue=c,sent="d",expected=span.expected(c)) for c in span.FRESH]
        for r in rows:
            if r["cue"] in ("ee ","i i"," mm","e  "," e ","  e"):
                r["sent"] = "a"
        counts = video.positions(rows)
        self.assertEqual(counts["singles"],dict(by_position=[1,1,1],complete=1))
        self.assertEqual(counts["doubles"],dict(by_position=[3,3,3],complete=1))
        self.assertEqual(counts["mixed"],dict(by_position=[4,4,4],complete=4))
        self.assertFalse(video.balanced(video.scores(rows))["above_both"])
        with self.assertRaises(ValueError):
            video.positions(rows[:-1])

    def test_equal_totals_preserve_paired_changes(self):
        rows = [dict(arm=arm,phase="blind",cue=c,sent=reply,expected=span.expected(c))
                for arm,reply in (("L","a"),("D","d")) for c in (" e ","m w","gl ","x"," ")]
        self.assertEqual(video.paired_changes(rows)["L"]["D"],dict(gained=[" e "],lost=["m w"]))
