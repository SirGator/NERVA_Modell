"""Replayed schedules are fixed across all controls."""
from unittest import TestCase

from . import repeat_audit, repeat_sham


class ShamTest(TestCase):
    def setUp(self):
        plan = repeat_audit.roles("P",[dict(sent="d") for _ in range(48)])
        self.series = {v:list(repeat_sham.schedule(plan,v)) for v in repeat_sham.VARIANTS}

    def test_counterbalanced(self):
        count = repeat_sham.verify_pair(self.series)
        self.assertGreater(count,0)
        self.assertEqual(count,sum(bool(v[2]) for v in self.series["original"]))
        self.assertEqual("".join(v[2] for v in self.series["pq"]),("pq"*count)[:count])
        self.assertEqual("".join(v[2] for v in self.series["qp"]),("qp"*count)[:count])
        self.assertEqual("".join(v[2] for v in self.series["blank"]),"")

    def test_false_control_is_detected(self):
        for j,t in ((0,("x ","","p")),(1,("xx","d","p")),(1,("x ","a","q"))):
            sequences = {k:list(v) for k,v in self.series.items()}
            sequences["pq"][j] = t
            with self.assertRaises(ValueError):
                repeat_sham.verify_pair(sequences)
