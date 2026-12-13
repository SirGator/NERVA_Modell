"""Synthetic E8 controls for overlap, timing, terminal layout and endpoint checks."""
from itertools import product
import unittest
from unittest.mock import patch

from . import refractory as r
from .test_terminal import feedback


class RefractoryTests(unittest.TestCase):
    def test_exactly_one_spike_at_the_first_available_time(self):
        for early, cue, demo in product((False, True), repeat=3):
            sets = [{17} if flag else set() for flag in (early, cue, demo)]
            spikes = r.spikes(100, *sets)
            times = [100+300*i for i, cells in enumerate(sets) if cells]
            self.assertEqual(spikes, [(times[0], 17)] if times else [])
        with self.assertRaisesRegex(ValueError, "channel"):
            r.spikes(1, {r.lesson.COPY}, set(), set())

    def test_change_only_one_partition_even_with_nonempty_baseline(self):
        base, target, later = {1, 2, 5}, {2, 3, 4}, {1, 2, 3}
        extra, earlier = r.mix(base, target, later)
        self.assertEqual(extra, {1, 2, 4})
        self.assertEqual(earlier, {2, 3, 5})
        self.assertEqual(r.mix(extra, earlier, later), (base, target))

    def test_silence_and_third_choice_are_distinct(self):
        self.assertEqual(r.category(None, None, None, None), "stable")
        self.assertEqual(r.category(None, None, "a", "d"), "cancelled")
        self.assertEqual(r.category("a", "d", None, None), "joint")
        self.assertEqual(r.category("a", "d", "d", "d"), "either")
        self.assertEqual(r.category("a", "d", "d", None), "extra_only")
        self.assertEqual(r.category(None, "a", None, "a"), "earlier_only")

    def test_flag_mixtures_exceeding_the_display_encoder_limit(self):
        limit = dict(extra=60, cue_advanced=12, demo_advanced=8)
        case = dict(extra=limit, earlier=dict(limit, extra=61), outcome="cancelled",
                    extra_drive=True, earlier_drive=True, extra_changed=0, earlier_changed=1)
        stats = r.summaries([dict(tests=dict.fromkeys(r.COMPARISONS, case))])["erase"]
        self.assertEqual((stats["changed"], stats["over_limit"], stats["over_limit_nonstable"]), (0, 1, 1))

    def test_preempted_cue_falls_below_threshold_and_all_four_endpoints_are_checked(self):
        # A weight of one decays below .25 after 600 us, but not after 300 us.
        row = feedback(3)
        row["net"].update(views=[[4], [4], []], spikes=[[1, 4]], end=50000)
        graph = {(4, 0): 1.0}
        masks = dict(blank=set(), erase=set(), original={4}, mirror={4})
        for table in ("ad", "da"):
            values = [r.lesson.potential({11: [1.]}, 611), 0.]
            blank = [r.lesson.potential({311: [1.]}, 611), 0.]
            row["sent"] = None
            row["net"]["drive"] = values
            record = dict(r.terminal.marker(row), original_key=None, original_drive=values,
                          blank=dict(key=table[0], values=blank), erase=dict(key=table[0], values=blank),
                          mirror=dict(key=None, values=values))
            with patch.object(r.lesson, "reconstruct", return_value=graph):
                event = r.compare(row, [], table, masks, record)
                self.assertEqual(event["tests"]["blank"]["outcome"], "earlier_only")
                self.assertEqual(event["endpoints"]["original"]["cue_advanced"], 1)
                self.assertEqual(r.summaries([event])["blank"]["changed"], 1)
                for key in ("blank", "erase", "mirror"):
                    altered = dict(record, **{key: dict(key=None, values=[0., 0.])})
                    with self.assertRaisesRegex(ValueError, key):
                        r.compare(row, [], table, masks, altered)
                with self.assertRaisesRegex(ValueError, "misaligned"):
                    r.compare(row, [], table, masks, dict(record, journal_index=4))
                with self.assertRaisesRegex(ValueError, "original"):
                    r.compare(row, [], table, masks, dict(record, original_drive=blank))
