"""Timing and provenance checks. These clock fixtures never enter a recording."""
from unittest import TestCase

from .cinema import Mark, actions_text, timeline
from .cinema_text import chapters, timestamp


class ClockTests(TestCase):
    def setUp(self):
        self.clock = [dict(start=1, captured=t, frame=i, repeated=n, fps=10)
                      for i, t, n in [(0, 20, 0), (1, 100001, 0), (3, 300100, 1)]]
        self.actions = [dict(t=t, type="keys", values=keys) for t, keys in
                        [(40000, ["q"]), (85000, []), (185000, ["backspace"]), (230000, [])]]
        self.rows = [dict(i=0, t=30000, decided=100001, sampled=275000)]

    def test_device_events_within_a_single_camera_interval(self):
        self.assertEqual(actions_text(self.actions), ["Down Q", "Up Q", "Down BACKSPACE", "Up BACKSPACE"])
        self.assertEqual(timeline(self.clock, self.rows, self.actions), [
            Mark(20, -1, -1, -1), Mark(100001, 0, 1, -1),
            Mark(100001, 0, 1, -1), Mark(300100, 0, 3, 0)])

    def test_resources_without_individual_timestamps_wait_for_next_pair(self):
        del self.rows[0]["sampled"]
        self.rows.append(dict(i=1, t=210000, decided=298000))
        marks = timeline(self.clock, self.rows, self.actions)
        self.assertEqual([m.resource for m in marks], [-1, -1, -1, 1])

    def test_rejects_missing_frame_and_missing_tail(self):
        with self.assertRaises(ValueError):
            timeline(self.clock[:2], self.rows, self.actions)
        self.clock[-1]["repeated"] = 0
        with self.assertRaises(ValueError):
            timeline(self.clock, self.rows, self.actions)

    def test_rejects_invisible_intermediate_pair(self):
        self.rows.append(dict(i=1, t=200000, decided=210000))
        self.rows.append(dict(i=2, t=220000, decided=250000))
        with self.assertRaises(ValueError):
            timeline(self.clock, self.rows, self.actions)

    def test_chapters_use_playback_time(self):
        stages = [(0, "setup"), (11, "practice"), (600, "shift"), (840, "zoom")]
        self.assertEqual(chapters(stages, 15, 1060),
                         "00:00 External setup / Shuffled key practice\n00:40 New position\n00:56 New size")
        self.assertEqual(timestamp(3601005), "01:00:01,005")
