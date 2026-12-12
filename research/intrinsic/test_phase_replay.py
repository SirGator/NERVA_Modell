"""Deterministic sensor boundaries and warm cell history, independent of archived data."""
from collections import Counter
import unittest

from .phase_replay import FRESH, START, TICKS, WINDOW, receptor


def simulate(series, start=START, old=None, cell=FRESH):
    trace = [Counter() for _ in range(TICKS*len(series))]
    events = []
    stream, final, raw = receptor(4096, start, old, cell, series, trace, events)
    return stream, final, raw, trace, events


class PhaseTest(unittest.TestCase):
    def test_exact_crossing_at_switch(self):
        state, cell, raw, trace, events = simulate([3.125, 0.])
        self.assertEqual(raw, 1)
        self.assertEqual(events, [(START+WINDOW+1, 4096, True)])
        self.assertEqual(trace[TICKS], {4096: 1})
        self.assertEqual(state, (START+WINDOW+1, 0., 0., 0, None))
        self.assertEqual(cell[3], 1)

    def test_repeated_values_and_pause(self):
        series = [2., 0., 0., 2., 2.]
        whole = simulate(series)
        self.assertEqual(whole[4], [(START+1+500_000+2*WINDOW, 4096, True)])
        for i in range(1, len(series)):
            a = simulate(series[:i])
            b = simulate(series[i:], START+i*WINDOW, a[0], a[1])
            self.assertEqual(whole[:2], b[:2])
            self.assertEqual(whole[3], a[3]+b[3])
            self.assertEqual(whole[4], a[4]+b[4])

    def test_inherited_refractory_interval(self):
        old_cell = (START-100, START-100, START+900, 12, 0.25, 0.75)
        _, cell, raw, trace, events = simulate([2000.], cell=old_cell)
        self.assertEqual(events[:3], [(START+501, 4096, False), (START+1001, 4096, True),
                                      (START+1501, 4096, False)])
        self.assertEqual((raw, cell[3], sum(t[4096] for t in trace)), (639, 331, 319))

    def test_fresh_phase_preserves_inactive_cell(self):
        cell = (START, START, START+1000, 7, 1., 0.25)
        stream, after, raw, _, _ = simulate([0., 0.], cell=cell)
        self.assertEqual((after, raw), (cell, 0))
        self.assertEqual(stream, (START+1, 0., 0., 0, None))

    def test_invalid_fundamental_rate(self):
        with self.assertRaises(ValueError):
            simulate([-1.])
