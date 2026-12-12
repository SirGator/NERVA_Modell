from unittest import TestCase

from .cursor import DISPLAYS, expected
from .cursor_score import scores, compare


class CursorScoreTests(TestCase):
    def test_perfect_width_shortcut_misses_all_padded_singletons(self):
        state = scores({s:"a" if len(s)==1 else "d" for s in DISPLAYS})
        self.assertEqual(state["disagree"],[])
        new = state["groups"]["new"]
        self.assertEqual((new["standard"],new["fixed"],new["unique"]),(8,4,8))
        self.assertEqual((new["left"],new["right"],new["double"]),(0,0,4))
        self.assertFalse(new["complete"])

    def test_double_is_not_counted_twice_in_unique_total(self):
        correct = {s:expected(s) for s in DISPLAYS}
        state = scores(correct)
        self.assertEqual(state["groups"]["all"]["unique"],24)
        self.assertTrue(state["groups"]["new"]["complete"])
        self.assertEqual(state["silent"],2)
        correct["vv"] = None
        new = scores(correct)["groups"]["new"]
        self.assertEqual((new["standard"],new["fixed"],new["unique"]),(7,11,15))
        with self.assertRaises(ValueError):
            scores({k:v for k,v in correct.items() if k!=" "})

    def test_all_starts_and_guests_are_required(self):
        def state(complete):
            return dict(groups=dict(new=dict(complete=complete)))
        results = [dict(seed=seed,branches={arm:dict(immediate=state(True),delayed=state(True))
                   for arm in ("x0","x1","y0","y1")}) for seed in (7811,7813)]
        results[1]["branches"]["y1"]["delayed"] = state(False)
        self.assertEqual(compare(results),{"0":dict(immediate=True,delayed=True),
                                           "1":dict(immediate=True,delayed=False)})
        with self.assertRaises(ValueError):
            compare([results[0]]*2)
