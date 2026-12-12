"""E9f viewer tests. No guest, checkpoint or previously recorded film required."""
import unittest

from PIL import Image, ImageChops, ImageColor, ImageDraw

from . import cinema_stop as video
from . import stop


def training(missed=()):
    rows = []
    for arm in video.ARMS:
        def reply(j,cue,example=None,feedback=None):
            expected = stop.expected(cue)
            sent = None if j in missed else expected
            rows.append(dict(i=len(rows),j=j,t=len(rows)+1,arm=arm,stage="training",phase="lesson",
                             cue=cue,example=example,feedback=feedback,expected=expected,sent=sent))
            return sent
        stop.practice(arm,video.LIMIT[arm],reply)
    return rows


class StopFilmTests(unittest.TestCase):
    def test_only_first_tries_advance_the_criterion(self):
        rows = training({2})
        plan = video.roles(rows)
        early = [plan[r["i"]] for r in rows if r["arm"]=="S"]
        self.assertEqual([s["role"] for s in early[2:5]],["first","example","retry"])
        self.assertEqual([len(s["covered"]) for s in early],[1,2,0,0,0,1,2,2,3])
        self.assertEqual(early[-1]["covered"],list(video.PRACTICE))

    def test_limit_with_no_successes(self):
        rows = training(range(48))
        plan = video.roles(rows)
        self.assertEqual(len(plan),48+32+48)
        self.assertTrue(all(not s["covered"] for s in plan.values()))

    def test_neither_pending_answer_nor_stop_time_leaks(self):
        def view(missed,done):
            layout = video.Layout(0,{},training(missed),[],"ad")
            image = Image.new("RGB",(1920,424))
            mark = video.lesson.Exposure(3,done,-1,-1,2,done)
            layout.current(ImageDraw.Draw(image),mark)
            return image
        self.assertIsNone(ImageChops.difference(view((),1),view({2},1)).getbbox())
        self.assertIsNotNone(ImageChops.difference(view((),2),view({2},2)).getbbox())

    def test_probe_counts_separate_subsets_and_controls(self):
        rows = [dict(cue=cue,sent="d",expected=stop.expected(cue)) for cue in stop.DISPLAYS]
        scores = video.scores(rows)
        self.assertEqual(len(rows),84)
        self.assertEqual(sum(scores[g][1] for g in video.GROUPS),82)
        self.assertEqual(scores["HJRT total"],(16,28))
        self.assertEqual(scores["BEKW total"],(16,28))
        self.assertEqual(scores["Earlier set"],(6,24))
        self.assertEqual(scores["Practice cues"],(1,3))
        self.assertEqual(scores["Own keys"],(1,2))
        self.assertEqual(sum(video.scores(rows[:2])[g][1] for g in video.GROUPS),
                         sum(bool(r["cue"].strip()) for r in rows[:2]))

    def test_activity_map_and_readout_boundaries(self):
        for phase,t in (("lesson",1520),("blind",620)):
            row = dict(i=0,phase=phase,net=dict(start=1,end=50000,spikes=[
                (1,1152),(1,1156),(t+1,1156),(t+2,1157),(t+1,33923),(t+1001,33923)]))
            image = Image.new("RGB",(1920,1080))
            count = video.metrics(row,image)
            self.assertEqual(count,dict(i=0,readout_us=t,by_readout=2,after_readout=2,both=1,
                                        active=3,population=32768,fraction=3/32768))
            for x,y,color in [(0,0,video.LILAC),(1,0,video.GOLD),(255,127,video.WHITE)]:
                self.assertEqual(image.getpixel((1624+x,505+y)),ImageColor.getrgb(color))
            row["net"]["spikes"].append((2,33924))
            with self.assertRaises(ValueError):
                video.metrics(row)
