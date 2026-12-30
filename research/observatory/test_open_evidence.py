"""Boundaries between recovered observations and a clean, independent guest."""

from pathlib import Path
from unittest import TestCase

from . import live, open_line, open_pause
from .open_interruption import check_events


class TestInterruption(TestCase):
    def test_require_the_whole_last_physical_action(self):
        rows = [{"i": 0, "sent": ["a", "kp_6"], "blocked_motion": None}]
        events = [
            {"type": k, "values": v, "origin": "neuronal"}
            for k, v in [("keys", ["a"]), ("abs", [1024, 0]), ("keys", [])]
        ]
        self.assertEqual(check_events(rows, events, [0, 0]), [1024, 0])
        for bad in (
            events[:-1],
            events + events,
            events[::-1],
            [dict(events[0], origin="extern"), *events[1:]],
        ):
            with self.assertRaises(ValueError):
                check_events(rows, bad, [0, 0])
        with self.assertRaises(ValueError):
            check_events([], events, [0, 0])

    def test_transfer_requires_guard_and_explicit_source(self):
        base = (Path("s"), Path("o"), Path("parent"), 50, 0.12)
        with self.assertRaises(ValueError):
            open_line.command(*base, transfer=True)
        for transfer in (True, False):
            marker = ["reference", "23", "578", "62", "703", "97"]
            args = live.argument_parser().parse_args(
                open_line.command(*base, transfer=transfer, marker=marker)
            )
            self.assertEqual(args.return_guest_marker, [marker])
            self.assertEqual(args.carry_model if transfer else args.resume, base[2])
            self.assertIsNone(args.resume if transfer else args.carry_model)
            self.assertEqual(args.apps, list(open_line.APPS))

    def test_only_selected_dark_frames_are_replaced(self):
        for keep in range(8):
            for reference in (13, 14, 23):
                actual = [open_pause.replacement(i, keep, reference) for i in range(40)]
                self.assertEqual(
                    actual, list(range(16 + keep)) + [reference] * (7 - keep) + list(range(23, 40))
                )
        for keep, reference in [(-1, 13), (8, 14), (0, 16)]:
            with self.assertRaises(ValueError):
                open_pause.replacement(16, keep, reference)
