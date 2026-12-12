from unittest import TestCase

from .dose import BASES
from .dose_score import comparison
from .spacing_score import relative_arrivals


def fixture(seed):
    branches = {}
    scores = dict(known=4,transfer=4,own=4)
    for base in BASES:
        for n in (12,24,36):
            branches[f"{base}-{n}"] = dict(states=[dict(scores=scores)]*n,
                    immediate=dict(scores=scores),delayed=dict(scores=scores),
                    retained=dict.fromkeys(scores,True))
    return dict(seed=seed,branches=branches)


class DoseScoreTests(TestCase):
    def test_equal_background_measured_from_each_window(self):
        def signal(t,port):
            return [dict(net=dict(start=t),noise=dict(arrivals=[[t+7,port]]))]
        self.assertEqual(relative_arrivals(signal(10,1)),relative_arrivals(signal(310,1)))
        self.assertNotEqual(relative_arrivals(signal(10,1)),relative_arrivals(signal(10,0)))

    def test_common_success_requires_every_start_at_the_same_step(self):
        first,second = fixture(7811),fixture(7813)
        second["branches"]["y450-36"]["states"][-1] = dict(scores=dict(known=2))
        result = comparison([first,second])
        self.assertEqual(result["450"]["all_correct_at"],list(range(1,36)))
        self.assertEqual(result["300"]["all_correct_at"],list(range(1,37)))
        first["branches"]["x300-24"]["states"][8] = dict(scores=dict(known=0))
        with self.assertRaisesRegex(ValueError,"noncumulative"):
            comparison([first,second])
        with self.assertRaisesRegex(ValueError,"guest"):
            comparison([second,second])
