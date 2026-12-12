"""E12 viewer tests. Use only synthetic rounds and screen hashes."""
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageDraw

from . import cinema_weave as video
from . import weave


def practice(arm,answers):
    rows = []
    def answer(j,cue,example=None):
        sent = answers[j%len(answers)]
        rows.append(dict(i=j,t=j+1,j=j,arm=arm,stage="training",phase="lesson",cue=cue,
                         example=example,sent=sent,expected=weave.expected(cue)))
        return sent
    weave.live(arm,56,answer)
    return rows


class WeaveFilmTests(unittest.TestCase):
    def test_examples_follow_the_first_attempt_across_reordered_rounds(self):
        for arm in "IJH":
            rows = practice(arm,["d","a",None,"d","a"])
            stages = video.roles(arm,rows)
            self.assertEqual([r["role"] for r in stages[:8]],["first"]*8)
            self.assertEqual([r["role"] for r in stages[-8:]],["last"]*8)
            cues = video.practice_summary(rows)
            for item in cues:
                self.assertEqual(item["examples"],0 if item["first_hit"] else 5)
            self.assertEqual(sum(r["tutor"] is not None for r in stages),40 if arm=="H" else 0)
            rows[48]["example"] = "d"
            with self.assertRaises(ValueError):
                video.roles(arm,rows)

    def test_tutor_ties_and_silence_use_only_earlier_replies(self):
        history = practice("J",[None])[:8]
        self.assertEqual(video.tutor(history),dict(cue="ll",sought="d",numerator=1,denominator=4))
        history[-2]["sent"] = "a"
        history[-1]["sent"] = "d"
        self.assertEqual(video.tutor(history),dict(cue="gl",sought="a",numerator=2,denominator=4))
        history.append(dict(cue="gl",sent="a"))
        self.assertEqual(video.tutor(history),dict(cue="g ",sought="d",numerator=2,denominator=4))

    def test_swapping_two_visits_cannot_pass_as_a_tutor_decision(self):
        rows = practice("H",["a"]*7+["d"])
        self.assertEqual(video.roles("H",rows)[8]["tutor"]["cue"],"g ")
        rows[8],rows[9] = dict(rows[9],j=8),dict(rows[8],j=9)
        with self.assertRaisesRegex(ValueError,"tutor order"):
            video.roles("H",rows)

    def test_no_choice_or_future_order_disclosed_in_the_overlay(self):
        def view(letter,done):
            rows = practice("H",["a"]*8+[letter])
            layout = video.Layout(0,{},rows,[],"ad")
            image = Image.new("RGB",(1920,424))
            mark = video.lesson.Exposure(9,7,-1,-1,8,done)
            layout.current(ImageDraw.Draw(image),mark)
            return image
        self.assertIsNone(ImageChops.difference(view("a",7),view("d",7)).getbbox())
        self.assertIsNotNone(ImageChops.difference(view("a",8),view("d",8)).getbbox())

    def test_probe_counts_distinguish_new_columns_and_earlier_displays(self):
        rows = [dict(arm=arm,phase="blind",cue=c,sent="d",expected=weave.expected(c))
                for arm in video.ARMS for c in weave.probes(7811)]
        video.check_scores(rows+[r for arm in "IJH" for r in practice(arm,"ad")])
        self.assertEqual(list(video.NOTES),[(arm,p) for arm,_,p,*_ in weave.units()])
        counts = video.scores(rows[:72])
        self.assertEqual(sum(counts[k][1] for k in video.GROUPS),70)
        self.assertEqual(counts["3-col total"],(16,28))
        self.assertEqual(counts["Earlier CFNS"],(16,28))
        self.assertEqual(counts["Practice cues"],(4,8))
        self.assertEqual(counts["Own keys"],(1,2))
        self.assertEqual(video.NEW,set(weave.NEW))
        self.assertEqual(set(video.GROUPS["3-col singles"]),{c.rjust(i+1).ljust(3) for c in "cfns" for i in range(3)})

    def test_different_doses_or_first_responses_in_j_and_h_fail(self):
        rows = [dict(arm=arm,phase="blind",cue=c,sent="d",expected=weave.expected(c))
                for arm in video.ARMS for c in weave.probes(7813)]
        rows += practice("I","ad")+practice("J","ad")+practice("H","da")
        with self.assertRaisesRegex(ValueError,"different first"):
            video.check_scores(rows)

    def test_equal_totals_preserve_paired_changes(self):
        rows = [dict(arm=arm,phase="blind",cue=c,sent=reply,expected=weave.expected(c))
                for arm,reply in (("H","a"),("J","d")) for c in (" c ","s f","sf","gl"," ")]
        self.assertEqual(video.paired_changes(rows)["J"],dict(gained=[" c "],lost=["s f"]))

    def test_rejects_an_unstable_or_early_three_column_cue(self):
        known = {str(i):str(i) for i in range(81)}
        images,keys,records,rows = {},dict(known),[],[]
        for j,cue in enumerate(weave.NEW):
            tile = Image.new("RGB",(2,2),(j,0,0))
            key = sha256(b"2,2:"+tile.tobytes()).hexdigest()
            images[key] = tile
            keys[cue] = key
            at = j*10
            rows.append(dict(cue=cue,t=at,shown=at+3,stimulus=key,before=key,after=key,
                             answer=key,demonstration=key))
            records.append(dict(cue=cue,samples=[[at+i,key] for i in range(1,4)]))
        def verify():
            content = "\n".join(map(json.dumps,records))
            with patch.object(Path,"read_text",return_value=content), \
                    patch.object(video.Image,"open",side_effect=lambda p: images[p.stem].copy()), \
                    patch.object(video.film,"digest",return_value="checked"):
                return video.verify_stable(Path("mock"),rows,known)
        self.assertEqual(verify(),(keys,"checked"))
        records[0]["samples"][1][1] = "changed"
        with self.assertRaises(ValueError):
            verify()
        records[0]["samples"][1][1] = keys[weave.NEW[0]]
        records[0]["samples"][0][0] = -1
        with self.assertRaises(ValueError):
            verify()
