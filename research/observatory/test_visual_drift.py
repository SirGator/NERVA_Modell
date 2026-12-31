"""Small event histories for the passive reconstruction, without native models."""

from unittest import TestCase

import numpy as np

from . import visual_drift as d


class DriftTests(TestCase):
    def test_seed_and_distributed_projection(self):
        weights, dest = d.wiring(33024)
        self.assertEqual(len(weights), 1024)
        self.assertEqual(dest[[0, 2]].tolist(), [310, 487])
        self.assertEqual(float(weights[0]), 0.6202200055122375)
        self.assertEqual(float(weights.sum(dtype=np.float64)), 667.7045096755028)
        np.testing.assert_array_equal(np.bincount(dest - 256), np.full(256, 4))

    def test_taper_and_soft_landing(self):
        k = d.kernel()
        self.assertEqual(k[0], 1.0)
        self.assertAlmostEqual(k[20000], np.exp(-1.0), places=6)
        self.assertAlmostEqual(k[96875], np.exp(-96875 / 20000) * 0.25, places=7)
        self.assertEqual(k[100000], 0.0)
        new = d.publish(
            np.array([0, 2, 1, 1, 0.00001], np.float32),
            np.array([-0.1, 0.1, 0.2, -0.2, -0.0002], np.float32),
        )
        self.assertEqual(new[0], 0.0)
        self.assertEqual(new[1], 2.0)
        self.assertAlmostEqual(new[2], 2 - np.exp(-0.2), places=6)
        self.assertAlmostEqual(new[3], np.exp(-0.2), places=6)
        self.assertGreater(new[4], 0.0)

    def test_precedes_simultaneous_post_after_cross_window_delay(self):
        m = d.Reconstruction(33024)
        stats = m.advance(np.array([[49500, 0]]), 50000)
        self.assertEqual(stats["arrivals"], 0)
        stats = m.advance(np.array([[50500, m.dst[0]]]), 100000)
        self.assertEqual(stats["arrivals"], 4)
        self.assertEqual(stats["post_spikes"], 1)
        self.assertEqual(stats["coincident"], 1)
        self.assertEqual(stats["ltp_raw"], float(d.PLUS))
        self.assertEqual(stats["ltd_raw"], 0.0)

    def test_nearest_partner_not_all_previous_spikes(self):
        m = d.Reconstruction(33024)
        events = np.array([[2000, m.dst[0]], [10000, m.dst[0]], [29000, 0], [49000, 0]])
        result = m.advance(events, 50000)
        self.assertEqual(result["ltp_events"], 0)
        self.assertEqual(result["ltd_events"], 2)
        self.assertAlmostEqual(
            result["ltd_raw"], float(d.MINUS) * (np.exp(-1) + np.exp(-2)), places=10
        )

    def test_control_preserves_every_neuron_and_window_count(self):
        events = np.array(
            [[1, 256], [3, 12], [20000, 501], [50000, 256], [50001, 401], [50001, 512]]
        )
        rotated = d.shift_post(events)

        def counts(x):
            return sorted(((t - 1) // 50000, i) for t, i in x)

        self.assertEqual(counts(events), counts(rotated))
        np.testing.assert_array_equal(rotated[rotated[:, 1] == 256, 0], [25000, 25001])
        self.assertEqual(sorted(d.shift_post(rotated).tolist()), sorted(events.tolist()))

    def test_equal_amplitudes_change_raw_balance_only(self):
        replay = d.Reconstruction(33024)
        start = float(replay.w.sum(dtype=np.float64))
        events = np.array([[1000, 0], [12000, replay.dst[0]], [21000, 0]])
        stats = replay.advance(events, 50000)
        stats["start_weight"] = start
        stats["end_weight"] = float(replay.w.sum(dtype=np.float64))
        totals = d.balance([stats])
        self.assertAlmostEqual(totals["raw_equal_amplitudes_net"], 0, places=10)
        self.assertLess(totals["raw_net"], 0)
        self.assertAlmostEqual(totals["published_net"], stats["ltp"] - stats["ltd"])

    def test_snapshot_rejects_mismatched_individual_edge_and_aggregate(self):
        m = d.Reconstruction(33024)
        groups = np.ones(512, dtype=np.int64)
        routes = [[0, 0, 0.0] for _ in range(9)]
        routes[1] = [1024, 0, float(m.w.sum(dtype=np.float64))]
        snapshot = {"routes": routes, "edges": [[0, 0, 310, float(m.w[0]), 1000]]}
        self.assertEqual(m.verify(snapshot, groups), routes[1][2])
        snapshot["edges"][0][3] += 0.01
        with self.assertRaisesRegex(ValueError, "mismatch"):
            m.verify(snapshot, groups)
        snapshot["edges"].clear()
        routes[1][2] += 0.01
        with self.assertRaisesRegex(ValueError, "mismatch"):
            m.verify(snapshot, groups)
