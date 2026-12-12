"""E13. Exercise vocabulary, balanced layouts and the visible teacher boundary."""
from collections import Counter
import unittest

from . import grid


class GridTest(unittest.TestCase):
    def test_positions(self):
        for cues,letters,n in ((grid.TRAIN,"gl",2),(grid.FRESH,"bkuv",4)):
            self.assertEqual(set("".join(cues)),set(letters+" "))
            masks = Counter(tuple(i for i,s in enumerate(c) if s!=" ") for c in cues)
            self.assertEqual(masks,dict.fromkeys(((0,),(1,),(2,),(0,1),(0,2),(1,2)),n))
            self.assertEqual(Counter(map(grid.expected,cues)),dict(a=3*n,d=3*n))
            self.assertEqual(set(map(len,cues)),{3})
        self.assertEqual(len(set(grid.DISPLAYS)),72)
        self.assertEqual([u[0] for u in grid.units() if u[2]=="blind"],list("BDCIMF"))
        self.assertEqual(sum(u[3] for u in grid.units()),732)
        for key in (7811,7813):
            self.assertCountEqual(grid.probes(key),grid.DISPLAYS)

    def test_partner_refuses_probes(self):
        for arm in "DCIMNQS":
            tutor = grid.Partner(arm)
            for cue in grid.FRESH+grid.NEW:
                with self.assertRaises(ValueError):
                    tutor.review(cue,2,"a")
            with self.assertRaises(ValueError):
                tutor.review("g  ",5,None)
        for arm in ("F","B",""):
            with self.assertRaises(ValueError):
                grid.Partner(arm)

    def test_application_after_assistance(self):
        for arm in "DCIMNQS":
            rows = []
            def reply(j,cue,example,feedback):
                self.assertEqual(j,len(rows))
                rows.append((cue,example,feedback and feedback["text"]))
                return grid.target(cue) if j%5==2 else None
            grid.practice(arm,60,reply)
            for i,c in enumerate(grid.TRAIN):
                group = rows[i*5:i*5+5]
                for k in (0,2,4):
                    self.assertEqual(group[k],(c,None,None))
                self.assertEqual(group[1][1],grid.target(c) if arm in "DCMQS" else None)
                self.assertEqual(group[3][1],grid.target(c) if arm=="D" else None)
                self.assertEqual([group[1][2],group[3][2]],
                                 list("qp") if arm in "IM" else list("pq") if arm in "QS" else [None,None])

    def test_fixed_feedback_and_reversed_roles_differ(self):
        for v in (2,4):
            q = grid.Partner("Q").review("gl ",v,"a")
            s = grid.Partner("S").review("gl ",v,"a")
            self.assertEqual(q[0],s[0])
            self.assertEqual(q[1]["text"],"p")
            self.assertEqual(s[1]["text"],"p" if v==2 else "q")
        with self.assertRaises(ValueError):
            grid.live("N",60,None)
