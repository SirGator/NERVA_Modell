"""E9f. Independent glyph scoring, preserved controls and paired test statistics."""
from itertools import product
from unittest import TestCase
from unittest.mock import Mock

from . import stop, stop_compare as compare, stop_score


class StopCompareTests(TestCase):
    def test_scoring_includes_all_pairs_and_never_credits_blank_controls(self):
        for j in range(3):
            answers = {c:("d",None,"a")[(j+i)%3] for i,c in enumerate(stop.probes(7811))}
            self.assertEqual(compare.counts(answers),stop_score.scores(answers))
        answers = {c:stop.expected(c) for c in stop.DISPLAYS}
        totals = compare.counts(answers)
        self.assertEqual((totals["new"],totals["old"],sum(totals["hits"].values())),(28,28,82))
        constant = compare.counts(dict.fromkeys(answers,"d"))
        self.assertEqual(constant["new"],16)
        for a,b in product(("h","j","r","t"),repeat=2):
            changed = answers.copy()
            changed[a+b] = "a"
            self.assertEqual(compare.counts(changed)["new"],27)
            del changed[a+b]
            with self.assertRaises(ValueError):
                compare.counts(changed)

    def test_compare_keys_only_on_the_reserved_alphabet(self):
        before = dict(replies=dict.fromkeys(stop.DISPLAYS,"d"))
        after = dict(replies=dict(before["replies"],hh="a",tj=None,xx="a"))
        self.assertEqual(compare.shifts(before,after),{"da":1,"d-":1})
        self.assertEqual(compare.shifts(after,before),{"ad":1,"-d":1})
        self.assertEqual(compare.contrast([(3,3),(1,5),(5,3),(3,2)]),
                         dict(better=2,equal=1,worse=1,total=-1))

    def test_reject_wrong_lesson_and_changed_noise(self):
        check = Mock()
        model = Mock(end=0)
        rows = [dict(j=j,cue="x ",feedback=None,example=None,expected="a",sent=stop.expected(c))
                for j,c in enumerate(stop.repeat.CYCLE*12)]
        with self.assertRaisesRegex(ValueError,"invalid external lesson"):
            compare.lesson(check,model,"L",rows,dict(steps=48,examples=0,mastery=False))
        with self.assertRaisesRegex(ValueError,"unmatched spontaneous drive"):
            compare.free(check,model,[],[[[50,0]]])

    def test_early_stopping_does_not_change_the_paired_denominator(self):
        def case(new,early):
            arms = {}
            for name in "SKL":
                n = new if name=="S" else 16
                test = dict(trained=["xx"],hits={},new=n,old=12)
                arm = dict(steps=35 if early and name=="S" else compare.stop_audit.LIMIT[name],
                           examples=14,mastery=early and name=="S",tests=[test]*4,
                           aligned=test,retained=False)
                arms[name] = arm
            return dict(arms=arms,baseline=dict(new=18),same_K=True,
                        changes={k:compare.Counter() for k in ("x0-K","K-S","S-L")})
        group = compare.summarize([case(16,False),case(18,True)])
        self.assertEqual((group["arms"]["S"]["early"],group["arms"]["S"]["n"]),(1,2))
        self.assertEqual(group["paired"]["S-L"]["new"],dict(better=1,worse=0,equal=1,total=2))
