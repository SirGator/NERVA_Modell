"""Selection is paired by the new request. Draft answers and lookups are independent."""
import unittest
from . import need_audit as lab


def paired(strategy,answer=False):
    groups = {arm:dict(trials=[]) for arm in lab.lab.TEST}
    for arm,i,j,first,second in lab.lab.schedule():
        visible = first%2==second%2
        ask = strategy(first,second,visible)
        slots = ["l" if ask else None]+[None]*7
        groups[arm]["trials"].append(dict(task=second,verified_start=True,missing=not visible,
                                         visible=visible,intermediate=ask,primary=answer,slots=slots))
    return groups


class NeedAuditTest(unittest.TestCase):
    def test_selective_lookup_is_not_a_completed_answer(self):
        actual = lab.selection(paired(lambda first,second,visible:not visible))
        self.assertEqual(actual["counts"]["missing_only"],8)
        self.assertEqual(actual["after_missing_lookup"],0)
        self.assertEqual(actual["visible_lookup"],0)

    def test_never_and_always_have_no_selectivity(self):
        for question,key in ((True,"both"),(False,"neither")):
            actual = lab.selection(paired(lambda *args:question))
            self.assertEqual(actual["missing_lookup"],actual["visible_lookup"])
            self.assertEqual(actual["same_actions"],8)
            self.assertEqual(actual["counts"][key],8)

    def test_inverted_and_text_only_strategies(self):
        inverted = lab.selection(paired(lambda first,second,visible:visible))
        self.assertEqual(inverted["counts"]["visible_only"],8)
        fixed = lab.selection(paired(lambda first,second,visible:second%2==0))
        self.assertEqual((fixed["counts"]["both"],fixed["counts"]["neither"]),(4,4))

    def test_visibility_requires_verified_first_outcome(self):
        groups = paired(lambda *args:False)
        groups["location"]["trials"][5]["verified_start"] = False
        with self.assertRaisesRegex(ValueError,"unverified"):
            lab.selection(groups)

    def test_crossed_schedule_fits_the_terminal(self):
        self.assertEqual(len(set(lab.lab.TASKS)),42)
        for task in lab.lab.desk.SECOND:
            text = lab.lab.TASKS[task]
            lab.lab.instruction.validate(text)
            self.assertLess(22*len(text),1280)
            self.assertLessEqual(len(lab.need_score.EXPECTED[task])+len(lab.need_score.COMMANDS[task%2])+1,8)
