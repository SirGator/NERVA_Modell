import unittest
from unittest.mock import patch

import numpy as np

from . import rounding as r


class RoundingTest(unittest.TestCase):
    def test_seeded_channel_and_pause_preserve_wait(self):
        first = [6480, 19360, 20940, 22585, 30080, 32215, 46811]
        self.assertEqual(r.poisson(42, 7, [120.]), first)
        self.assertEqual(r.poisson(42, 7, [0., 0.]), [])
        self.assertNotEqual(r.poisson(42, 8, [120.]), first)
        direct = r.poisson(42, 7, [120., 120.])
        delayed = r.poisson(42, 7, [120., 0., 120.])
        self.assertEqual(delayed, first+[t+r.WINDOW for t in direct[len(first):]])

    def test_one_microsecond_fiber_refractory_and_last_arrival(self):
        # A simultaneous input is summed, the exact 1 ms boundary is eligible.
        root = [1, 1, 500, 1000, 1001, 49_999, 50_000]
        self.assertEqual(r.sensor(0, root, 50_000, False), [2, 1002, 50_000])

    def test_local_homeostasis_changes_output_under_identical_input(self):
        root = list(range(500, 800_000, 10_000))
        fixed = r.sensor(0, root, 800_000, False)
        adaptive = r.sensor(0, root, 800_000, True)
        self.assertEqual(fixed, [t+1 for t in root])
        self.assertEqual(adaptive[:8], fixed[:8])
        self.assertEqual(len(adaptive), 51)
        self.assertTrue(set(adaptive) < set(fixed))

    def test_timestamp_multiplicity_and_window_crossing(self):
        result = r.comparison([[10, 10, 50_000], [20]], [[10, 11, 50_001], [20, 40]], root=True)
        self.assertEqual(result["native_only"], 2)
        self.assertEqual(result["template_only"], 3)
        self.assertEqual(result["count_changed_channels"], 1)
        self.assertEqual(result["count_changed_channel_windows"], 3)
        self.assertEqual(result["channel_slot_delta"], {0: {0: -1, 1: 1}, 1: {0: 1}})
        self.assertEqual(result["first_channel"], 0)
        self.assertEqual((result["first_us"], result["max_shift_us"]), (10, 1))

    def test_logged_sensor_spikes_are_required(self):
        cfg = r.settings("frozen", 71, 128)
        row = dict(i=0, trial=0, arm="frozen", seed=71, cells=128, cycle="a", image="key")
        net = dict(events=[[100, 4]], omitted=0, spikes=1, start=1, end=50_000)
        rates = {"key": np.zeros(256)}
        with patch.object(r, "unpack", side_effect=[dict(config=cfg), net]):
            with self.assertRaisesRegex(ValueError, "channel 4"):
                r.trial(r.Path("."), [row], rates, rates)
        with patch.object(r, "unpack", side_effect=[dict(config=cfg), dict(net, omitted=1)]):
            with self.assertRaisesRegex(ValueError, "incomplete spike"):
                r.trial(r.Path("."), [row], rates, rates)
