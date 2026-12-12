"""E8d. The displayed capture time and the simulated gap have separate clocks."""
from copy import deepcopy
from unittest import TestCase

from . import cinema_spacing as film


def trial(lag, blind=False):
    net = dict(start=1,views=[[],[1,2],[] if blind else [2,3]])
    onset = 301 if blind else 601-lag
    net["spikes"] = [[onset,1],[onset,2]] + ([] if blind else [[601,3]]) + [[721,1152]]
    demo = 100 if blind else 100+lag*1000+149177
    return dict(t=1,shown=100,shown_demo=demo,seen=demo+1,net=net,
                j=0,phase="blind" if blind else "lesson")


class SpacingCinemaTests(TestCase):
    def test_device_time_and_model_gap(self):
        for lag in film.LAGS:
            row = trial(lag)
            film.check_clocks(row,lag)
            self.assertAlmostEqual(film.capture_ms(row),lag+149.177)
            self.assertIn(f"{lag+149.177:.1f} ms",film.Layout.prompt(row)[1])
            with self.assertRaises(ValueError):
                film.check_clocks(dict(row,shown_demo=99+lag*1000),lag)

    def test_fixed_blind_timing(self):
        for lag in film.LAGS:
            row = trial(lag,True)
            film.check_clocks(row,lag)
            self.assertIn("+300 µs",film.Layout.prompt(row)[1])
            with self.assertRaises(ValueError):
                film.check_clocks(dict(row,shown_demo=101),lag)
            row["net"]["spikes"][0][0] += 1
            with self.assertRaises(ValueError):
                film.check_clocks(row,lag)

    def test_spurious_second_spike_and_stale_clock(self):
        row = trial(600)
        duplicate = deepcopy(row)
        duplicate["net"]["spikes"].append([601,2])
        with self.assertRaises(ValueError):
            film.check_clocks(duplicate,600)
        with self.assertRaises(ValueError):
            film.check_clocks(row,300)
