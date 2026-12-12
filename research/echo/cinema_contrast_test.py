"""Synthetic E11 film checks without device or guest access."""
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw

from . import cinema_contrast as video
from . import contrast


def practice(arm,misses=()):
    rows = []
    def answer(j,cue,example=None):
        target = contrast.target(cue)
        sent = None if j in misses else target
        rows.append(dict(i=j,t=j+1,j=j,arm=arm,stage="training",phase="lesson",cue=cue,
                         example=example,sent=sent,expected=target))
        return sent
    contrast.live(arm,56,answer)
    return rows


class ContrastFilmTests(unittest.TestCase):
    def test_examples_follow_the_first_answer_only(self):
        for arm,count in (("A",10),("D",40),("U",0)):
            rows = practice(arm,{0,8,13,49})
            stages = video.roles(arm,rows)
            self.assertEqual(sum(r["role"]=="example" for r in stages),count)
            self.assertEqual([r["role"] for r in stages[::7]],["first"]*8)
            self.assertEqual([r["role"] for r in stages[6::7]],["last"]*8)
            groups = video.practice_summary(rows)
            self.assertEqual(sum(g["examples"] for g in groups),count)
            self.assertEqual(sum(g["first_hit"] for g in groups),6)
            self.assertEqual(sum(g["last_hit"] for g in groups),7)
            rows[6]["example"] = "a"
            with self.assertRaises(ValueError):
                video.roles(arm,rows)

    def test_future_teaching_does_not_disclose_a_missed_answer(self):
        def view(misses,done):
            layout = video.Layout(0,{},practice("A",misses),[],"ad")
            image = Image.new("RGB",(1920,424))
            mark = video.lesson.Exposure(1,-1,-1,-1,0,done)
            layout.current(ImageDraw.Draw(image),mark)
            return image
        self.assertIsNone(ImageChops.difference(view((),-1),view({0},-1)).getbbox())
        self.assertIsNotNone(ImageChops.difference(view((),0),view({0},0)).getbbox())

    def test_groups_and_controls_are_disjoint(self):
        rows = [dict(arm=arm,phase="blind",cue=c,sent="d",expected=contrast.expected(c))
                for arm in video.ARMS for c in contrast.probes(7811)]
        video.check_scores(rows+[r for arm in "ADU" for r in practice(arm)])
        self.assertEqual(list(video.NOTES),[(arm,p) for arm,_,p,*_ in contrast.units()])
        counts = video.scores(rows[:72])
        self.assertEqual(sum(counts[k][1] for k in video.GROUPS),70)
        self.assertEqual(counts["CFNS total"],(16,28))
        self.assertEqual(counts["HJRT total"],(16,28))
        self.assertEqual(counts["Practice cues"],(4,8))
        self.assertEqual(counts["Own keys"],(1,2))
        self.assertEqual(counts["x trials"],(1,4))

    def test_equal_totals_preserve_paired_changes(self):
        rows = [dict(arm=arm,phase="blind",cue=c,sent=reply,expected=contrast.expected(c))
                for arm,reply in (("A","a"),("U","d")) for c in ("c","sf","hj","gl"," ")]
        self.assertEqual(video.paired_changes(rows)["U"],dict(gained=["c"],lost=["sf"]))

    def test_teaching_uses_the_standard_cue_time(self):
        state = SimpleNamespace(edges={},advance=lambda _: None)
        views = [[],[1],[2]]
        net = dict(start=1,neurons=1157,synapses=5,edges=[0,0],active=views[1],views=views,
                   consequence=[],drive=[0.,0.],spikes=[(301,1),(601,2)])
        row = dict(i=0,phase="lesson",cue="gl",example="d",port=None,sent=None,net=net,
                   before="",after="",stimulus="gl",demonstration="gld",answer="")
        meta = dict(blank="",hidden=1,wiring=101,units=[dict(parent="V64",child="D",start=0,count=1)])
        texts = {s:s for s in ("","gl","gld")}
        with patch("echo.contrast_audit.schedule",return_value="ad"), \
                patch.object(video,"check_scores"), \
                patch.object(video.field_audit,"projection",return_value={1:[],2:[]}):
            self.assertEqual(video.validate([row],meta,state,[],texts),"ad")
            net["spikes"][0] = (1,1)
            with self.assertRaises(ValueError):
                video.validate([row],meta,state,[],texts)

    def test_rejects_an_unstable_or_early_appended_example(self):
        known = ("",*contrast.revision.DISPLAYS)
        cues = (*contrast.TRAIN,*contrast.FRESH)
        displays = [*known,*cues,*(c+contrast.target(c) for c in contrast.TRAIN)]
        images,keys = {},{}
        for j,cue in enumerate(displays):
            tile = Image.new("RGB",(2,2),(j,0,0))
            key = sha256(b"2,2:"+tile.tobytes()).hexdigest()
            images[key] = tile
            keys[cue] = key
        records,rows = [],[]
        for j,text in enumerate(displays[len(known):]):
            cue = text if j<36 else text[:-1]
            example = None if j<36 else text[-1]
            start = j*10
            at = start+(8 if example else 4)
            rows.append(dict(cue=cue,example=example,t=start,shown=start+4,shown_demo=at,
                             stimulus=keys[cue],demonstration=keys[text]))
            records.append(dict(cue=text,samples=[[n,keys[text]] for n in range(at-2,at+1)]))
        def verify():
            content = "\n".join(map(json.dumps,records))
            with patch.object(Path,"read_text",return_value=content), \
                    patch.object(video.Image,"open",side_effect=lambda p: images[p.stem].copy()), \
                    patch.object(video.film,"digest",return_value="checked"):
                return video.verify_stable(Path("mock"),rows,{c:keys[c] for c in known})
        self.assertEqual(verify(),(keys,"checked"))
        records[-1]["samples"][1][1] = keys["ll"]
        with self.assertRaises(ValueError):
            verify()
        records[-1]["samples"][1][1] = keys["lld"]
        records[-1]["samples"][0][0] = rows[-1]["shown"]-1
        with self.assertRaises(ValueError):
            verify()
