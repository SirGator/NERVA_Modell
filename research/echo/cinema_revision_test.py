"""E10 renderer checks on synthetic examples without guest access."""
from types import SimpleNamespace
import unittest

from PIL import Image, ImageChops, ImageColor, ImageDraw

from . import cinema_revision as video
from . import revision


class RevisionFilmTests(unittest.TestCase):
    def test_choice_key_and_delivered_image_have_distinct_release_times(self):
        meta = dict(blank="empty",templates={"alpha":"a"})
        for arm in ("V16","V64","C16","C64"):
            row = dict(i=27,phase="free",arm=arm,sent="a",captured=110,answer="alpha")
            visible = arm.startswith("V")
            if not visible:
                row.update(observed="empty",observed_at=230)

            def cards(decided,now,sample):
                mark = SimpleNamespace(decided=decided,captured=now,sample=sample)
                return [value for _,value,_ in video.free_cards(row,mark,meta)]
            self.assertEqual(cards(26,50,26),["…","…","…"])
            self.assertEqual(cards(27,100,26),["a","…","…"])
            self.assertEqual(cards(27,110,26),["a","a","…"])
            self.assertEqual(cards(27,230,26),["a","a","…"])
            self.assertEqual(cards(27,250,27),["a","a","a" if visible else "Blank"])
            self.assertEqual(video.completed_label(row,meta),
                             "Guest a   →   Model "+("a" if visible else "Blank"))
            row.update(sent=None,answer="empty")
            self.assertEqual(cards(27,250,27),["Silent","Blank","Blank"])
            self.assertEqual(video.completed_label(row,meta),"Guest Blank   →   Model Blank")

    def test_blind_control_uses_visible_response_and_hides_unresolved_scores(self):
        def view(sent,decided):
            row = dict(phase="blind",arm="C64",stage="immediate",t=1,j=0,i=0,
                       cue="a",sent=sent,answer=sent,expected="a")
            self.assertEqual(video.feedback(row),sent)
            layout = video.Layout(0,{},[row],[],"ad")
            image = Image.new("RGB",(1920,424))
            mark = video.lesson.Exposure(2,-1,-1,-1,0,decided)
            layout.current(ImageDraw.Draw(image),mark)
            return image
        self.assertIsNone(ImageChops.difference(view("a",-1),view("d",-1)).getbbox())
        self.assertIsNotNone(ImageChops.difference(view("a",0),view("d",0)).getbbox())

    def test_probe_counts_separate_own_keys_and_unscored_controls(self):
        rows = [dict(cue=cue,sent="d",expected=revision.expected(cue)) for cue in revision.DISPLAYS]
        scores = video.scores(rows)
        self.assertEqual(len(rows),36)
        self.assertEqual(sum(scores[g][1] for g in video.GROUPS),34)
        self.assertEqual(scores["HJRT total"],(16,28))
        self.assertEqual(scores["x trials"],(1,4))
        self.assertEqual(scores["Own keys"],(1,2))
        self.assertEqual(set(video.NOTES),{(a,p) for a,_,p,*_ in revision.units()})

    def test_activity_map_and_readout_boundaries(self):
        for phase,t in (("lesson",620),("blind",620),("free",10000)):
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
