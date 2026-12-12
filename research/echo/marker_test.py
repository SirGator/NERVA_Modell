from collections import Counter
import unittest

from . import marker


class MarkerTests(unittest.TestCase):
    def test_inversion_cannot_change_when_an_example_is_offered(self):
        for group,cue in enumerate(marker.CUES):
            target = "d" if cue=="xx" else "a"
            for step in (1,2):
                for visible in (None,"a","d"):
                    responses = [marker.MarkerTutor(a).review(group,step,visible) for a in marker.ARMS]
                    self.assertEqual({e for e,f in responses},{target if visible!=target and step==1 else None})
                    self.assertIsNone(responses[0][1])
                    letters = [f["text"] for _,f in responses[1:3]]
                    self.assertEqual(letters,list("pq" if visible==target else "qp"))

    def test_sham_balanced_at_every_cue_and_role(self):
        teacher = marker.MarkerTutor("S")
        for i in (1,2):
            for cue in set(marker.CUES):
                letters = [teacher.review(g,i,None)[1]["text"] for g,c in enumerate(marker.CUES) if c==cue]
                self.assertEqual(Counter(letters)["p"],len(letters)//2)

    def test_observe_then_correct_then_retry(self):
        seen = []
        def perform(j,cue,example=None,feedback=None):
            seen.append((j,cue,example,feedback and feedback["text"]))
            return (None,"a","d")[j%3]
        marker.practice("P",24,perform)
        self.assertEqual(seen[:3],[(0,"x ",None,None),(1,"x ","a","q"),(2,"x ",None,"p")])
        self.assertTrue(all(e is None for i,c,e,f in seen if i%3!=1))
        self.assertTrue(all(f is None for i,c,e,f in seen if i%3==0))
        self.assertEqual([u[4:] for u in marker.units() if u[2]=="blind"],[(a,None) for a in marker.ARMS])
