"""E10. Test the separation between recording a physical key and observing its effect."""
from unittest import TestCase
from unittest.mock import Mock, patch

from . import lesson, revision


class RevisionTest(TestCase):
    def test_schedule_and_blind_images(self):
        names = {p for _,_,phase,_,p,_ in revision.units() if phase=="blind"}
        self.assertEqual(names,{"K","W","V16","V64","C16","C64"})
        self.assertEqual(sum(block[3] for block in revision.units()),380)
        for seed in (7811,7813):
            cues = revision.probes(seed)
            self.assertEqual(len(set(cues)),36)
            self.assertTrue(all(revision.expected(c)==c for c in ("a","d")))
            self.assertEqual(sum(revision.expected(c) is None for c in cues),2)
            seen = []
            revision.practice(seed,"wrong",36,lambda i,c,e:seen.append(c+e))
            self.assertEqual(seen,["ad","da"][::1 if seed==7811 else -1]*18)
            with self.assertRaises(ValueError):
                revision.practice(seed,"B",36,None)

    def test_timing_control_does_not_replace_the_action(self):
        for cleared in (False,True):
            for port in (0,1,None):
                with self.subTest(cleared=cleared,port=port),patch.object(lesson.time,"sleep"), \
                        patch.object(lesson,"now",side_effect=[11,12,16]):
                    key = "da"[port] if port is not None else None
                    screen = Mock(table="da",templates={"a":"a","d":"d"})
                    screen.empty.side_effect = [("start",10,"blank"),("fresh",15,"blank")]
                    screen.grab.return_value = ("physical",13,key or "blank")
                    steps = []
                    def decide(*images):
                        self.assertEqual(images,("start",)*4)
                        steps.append("decision")
                        return dict(choice=port,noise={})
                    def observe(image):
                        steps.append(image)
                        return dict(choice=port)
                    screen.clear.side_effect = lambda:steps.append("clear")
                    screen.write.side_effect = lambda sent,origin:steps.append((sent,origin))
                    row,visible = lesson.Screen.turn(screen,decide,observe,"free",None,None,None,False,
                                                     sample_after_clear=cleared,hold_effect=True)
                    self.assertEqual((row["answer"],row["sent"],visible),(key or "blank",key,key))
                    self.assertEqual(row.get("observed"),"blank" if cleared else None)
                    self.assertEqual(row.get("observed_at"),15 if cleared else None)
                    self.assertEqual(steps,["decision"]+([(key,"spontaneous")] if key else [])+
                                     (["clear"] if key and cleared else [])+
                                     ["fresh" if cleared else "physical"]+
                                     (["clear"] if key and not cleared else []))

    def test_control_never_applies_in_a_lesson_or_probe(self):
        for phase in ("blind","lesson"):
            with self.assertRaises(ValueError):
                lesson.Screen.turn(None,None,None,phase,"d",None,None,False,sample_after_clear=True)
