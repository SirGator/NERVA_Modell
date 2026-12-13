"""Balanced comparisons of requests with both visible histories in H234."""
import unittest
from . import transfer_audit as audit


def cases(action):
    out = {arm:dict(trials=[]) for arm in audit.lab.TEST}
    for arm,part,j,first,second in audit.lab.schedule():
        match = action(first,second)==second%2
        out[arm]["trials"].append(dict(trial=j,previous={"task":first},task=second,
              both=match,first_free=match,repeated=(second%2==first%2)))
    return out


class CrossingTests(unittest.TestCase):
    def test_histories_are_exactly_balanced(self):
        for strategy in (lambda f,s:f%2, lambda f,s:1-f%2):
            c = audit.crossed(cases(strategy))
            self.assertEqual(c["both"],8)
            self.assertEqual(c["by_text"],[1]*8)
            self.assertEqual(c["by_pair"],[2]*4)
            self.assertEqual(sorted([c["switch"],c["repeat"]]),[0,8])

    def test_constant_action_can_match_four_texts_twice(self):
        c = audit.crossed(cases(lambda f,s:0))
        self.assertEqual(c["by_text"],[2,0]*4)
        self.assertEqual(c["by_history_pair"],[1]*8)
        self.assertEqual(c["both"],8)

    def test_matched_responses(self):
        c = audit.crossed(cases(lambda f,s:s%2))
        self.assertEqual(c["both"],16)
        self.assertEqual(c["by_pair"],[4]*4)
        self.assertEqual(c["by_text"],[2]*8)

    def test_wrong_history_is_detected(self):
        arms = cases(lambda f,s:0)
        arms["contents"]["trials"][5]["previous"]["task"] = 9
        with self.assertRaisesRegex(ValueError,"unpaired"):
            audit.crossed(arms)
