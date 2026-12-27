"""Small causal checks for the prefix study, independent of the simulator."""
from unittest import TestCase

from timing import BASE, decide, observations


class Timing(TestCase):
    def test_decision_returns_before_future_spikes(self):
        def prefix():
            yield 5, None, 2.0
            yield 10, 0, 0.1
            yield 15, 2, 0.25
            raise AssertionError("looked ahead")
        self.assertEqual(decide(prefix(), ("lead", 0.25)), (15, 2))
        self.assertEqual(decide(prefix(), ("lead", 0)), (10, 0))
        self.assertEqual(decide(prefix(), ("fixed", 5)), (5, None))

    def test_falls_back_to_real_terminal_choice(self):
        sequence = [(5, 0, 0.25), (50, 1, 0.06)]
        self.assertEqual(decide(sequence, ("lead", 1.5)), decide(sequence, BASE))

    def test_stale_winner_and_tie_cannot_trigger(self):
        row = dict(prefixes="/".join(["0,0,0,0,0,0,0,0"] * 9))
        for field in ("before", "out", "spikes"):
            for i in range(4):
                row[field + str(i)] = "0"
        self.assertEqual(decide(observations(row), ("lead", 0)), (50, None))
        row["prefixes"] = "1,1,0,0,1,1,0,0/" + row["prefixes"].split("/", 1)[1]
        self.assertEqual(next(observations(row)), (5, None, 0))
        with self.assertRaises(ValueError):
            tuple(observations(row))
