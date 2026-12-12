import unittest
from unittest.mock import patch

from . import lesson as m


class BoundaryTests(unittest.TestCase):
    def test_blind_branches_cannot_train_or_become_parents(self):
        names = set()
        for arm,stage,phase,count,parent,child in m.units():
            self.assertTrue(parent is None or parent in names)
            self.assertEqual(child is None,phase=="blind")
            if phase=="blind":
                self.assertEqual(count,12)
                self.assertIn(stage,("before","immediate","delayed"))
            else:
                self.assertNotIn(child,names)
                names.add(child)
        self.assertEqual(len(names),18)
        for seed in [7811,7813]:
            self.assertCountEqual(m.blind(seed),list(m.CUES)*2)
        with self.assertRaises(ValueError), m.process("ignored",7811,"blind"):
            pass
        with self.assertRaises(ValueError), m.process("ignored","x","blind","saved"):
            pass

    def test_matched_probes_and_free_practice(self):
        for arm in m.ARMS:
            branch = [r for r in m.units() if r[0]==arm]
            self.assertEqual(branch[0][4],"wrong")
            self.assertEqual(sum(r[3] for r in branch[:-3]),12)
            self.assertEqual([r[1:] for r in branch[-3:]],[
                ("immediate","blind",12,arm,None),
                ("interval","free",32,arm,arm+"-late"),
                ("delayed","blind",12,arm+"-late",None)])

    def test_explanation_uses_previous_visible_reply(self):
        results = []
        replies = ["d","a","a","d"]
        def answer(i,cue,example,feedback):
            results.append((cue,example,feedback and feedback["kind"]))
            return replies[i]
        m.teach("C",4,0,"environment",None,answer)
        self.assertEqual(results,[("x",None,None),("x","a","correction"),
                                  ("xx",None,"improvement"),("xx","d","contrast")])
        results.clear()
        m.teach("I",4,0,"environment",None,answer)
        self.assertEqual([ex for _,ex,_ in results],[None]*4)
        self.assertEqual(results[1],("x",None,"correction"))

    def test_wrong_examples_fixed_independently_of_wiring(self):
        for arm in ("R","wrong","D","X","M"):
            for offset in range(2):
                out = []
                m.teach(arm,4,offset,"environment",None,
                        lambda i,c,e,f:out.append((c,e,f)))
                for cue,ex,fb in out[:2]:
                    self.assertIsNone(fb)
                    self.assertEqual(ex == m.TARGET[cue],arm in ("D","M"))
                if arm in ("X","M"):
                    self.assertIsNone(out[2][1])
                    self.assertEqual(out[3][0],out[2][0])
                    self.assertEqual(out[3][1]==m.TARGET[out[3][0]],arm=="M")

    @patch("echo.lesson.Tutor")
    def test_no_teacher_for_static_demonstrations(self,teacher):
        for arm in ("D","R","wrong"):
            m.teach(arm,4,0,"ai",1234,lambda *_:None)
        teacher.assert_not_called()

    def test_block_feedback_before_any_screen_or_action(self):
        for phase in ("blind","free"):
            for example,feedback in [("d",None),(None,{"text":"try d"})]:
                with self.assertRaises((ValueError,AssertionError)):
                    m.Screen.turn(None,None,None,phase,None if phase=="free" else "x",
                                  example,feedback,False)

    def test_long_exposure_changes_only_the_initial_dose(self):
        default,long = list(m.units()),list(m.units(12))
        self.assertEqual([(a,b) for a,b in zip(default,long,strict=True) if a!=b],
                         [(("wrong","mislead","lesson",4,"base","wrong"),
                           ("wrong","mislead","lesson",12,"base","wrong"))])
        with self.assertRaises(ValueError):
            list(m.units(8))
