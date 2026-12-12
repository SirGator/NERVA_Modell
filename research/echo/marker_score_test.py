"""E9c. Scoring must separate presence, identity, correctness and previous silence."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from observatory import journal
from . import marker_score as score


def trial(arm,shown,previous,blank,p,q):
    outcomes = {k:dict(sent=v,net=dict(drive=[i,0]))
                for i,(k,v) in enumerate(zip(score.SYMBOLS,(blank,p,q),strict=True))}
    prior = "silent" if previous is None else "right" if previous=="a" else "wrong"
    return dict(arm=arm,expected="a",shown=shown,previous=previous,
                prior=prior,example=None,outcomes=outcomes)


class MarkerScore(unittest.TestCase):
    def test_correct_label_vs_control(self):
        # Same effect of image p, opposite effect of the assigned code.
        for arm,key,helps,harms in (("P","p",1,0),("Q","q",0,1)):
            result = score.compare([trial(arm,key,"a","a","a","d")])
            self.assertEqual(result["relative"]["swapped"],dict(helps=helps,harms=harms))
            self.assertEqual(result["relative"]["absent"],dict(helps=0,harms=harms))
            self.assertEqual(result["by_image"]["q"]["switches"],1)

    def test_presence_and_identity(self):
        for arm in ("S","N"):
            result = score.compare([trial(arm,"p" if arm=="S" else "blank","d","a","d","d")])
            self.assertEqual((result["drives"],result["keys"],result["reverts"]),(1,0,int(arm=="S")))
            self.assertNotIn("relative",result)

    def test_silence_neither_repeats_nor_switches(self):
        result = score.compare([trial("P","q",None,None,None,"a")])
        self.assertEqual(result["previous"]["silent"],1)
        for group in result["by_image"].values():
            self.assertEqual(group["repeats"]+group["switches"],0)

    def test_require_distinct_and_consistent_images(self):
        def row(symbol,image):
            return dict(feedback=dict(text=symbol),before="B",after=image)
        rows = [row("p","P"),row("q","Q")]
        self.assertEqual(score.markers(rows,"B"),dict(blank="B",p="P",q="Q"))
        for bad in (rows[:1],rows+[row("p","Q")],[row("p","Q"),row("q","Q")]):
            with self.assertRaises(ValueError):
                score.markers(bad,"B")

    def test_resume_from_actual_chain_only(self):
        with TemporaryDirectory() as name:
            folder = Path(name)
            source = folder/"x0"
            source.write_text("start")
            expected = folder/"recorded"
            expected.write_text("startBQP")
            calls = []
            def fake(rec,parent,target,row,screen):
                previous = parent.read_text()
                calls.append((previous,screen))
                target.write_text(previous+screen)
                return dict(sent="a",net={"start":len(previous)})
            rows = [dict(arm="P",i=j,expected="a",example=None,net=dict(start=5+j),
                         sent="a",feedback=dict(text=k) if k else None)
                    for j,k in enumerate((None,"q","p"))]
            with patch.object(score,"step",fake):
                trials = score.substitutions(None,source,rows,dict(blank="B",q="Q",p="P"),
                                             folder,journal.fingerprint(expected))
            self.assertEqual(len(trials),2)
            self.assertEqual([x for x,_ in calls],["start"]+["startB"]*3+["startBQ"]*3)
            self.assertEqual(source.read_text(),"start")
