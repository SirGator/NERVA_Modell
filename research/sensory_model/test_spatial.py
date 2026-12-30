"""Spatial measurements only receive the signed residual field."""

from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw
from sensory_organization.trials import NOVEL, TRAIN

from .model import compute, executable, field
from .spatial import LAYOUTS, measure, picture_bank, signed


class ReceptiveFields(TestCase):
    def test_same_capacity_and_translated_electrodes_for_the_recordings(self):
        for mode in LAYOUTS:
            eye = picture_bank(mode)
            self.assertEqual(len(eye), 70)
            for key, code in eye.items():
                signal = signed(raw("still")[key])
                self.assertEqual(len(code), 24 if signal else 0)
                self.assertEqual(tuple(sorted(set(code))), code)
                self.assertEqual(measure(signal, mode), list(code))
                self.assertEqual(measure([s + 1281 for s in signal], mode), list(code))
            for view in (*TRAIN, *NOVEL):
                self.assertNotEqual(eye[view, "w"], eye[view, "g"])
                self.assertEqual(len({eye[view, c] for c in "imcxhry"}), 7)

    def test_halves_have_disjoint_addresses_and_replicate_the_chosen_field(self):
        a, b, c = [picture_bank(s) for s in ("broad", "focal", "paired")]
        for k, r in c.items():
            self.assertEqual(r, a[k][:12] + b[k][12:])
            for book in (a, b):
                self.assertEqual(book[k][12:], tuple(t + 64 for t in book[k][:12]))
        with self.assertRaises(ValueError):
            measure([1, -1], "focal")
        with self.assertRaises(ValueError):
            measure([0], "single")

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_native_mixed_polarity_blank_and_isolated_signal(self):
        data = [
            [
                (p, [v] * 3)
                for p, v in [(0, 200), (2, -255), (7, 85), (2563, -80), (2564, 90), (4000, 45)]
            ],
            [(1281, [-255] * 3)],
            [],
            raw("still")["bold", "i"],
        ]
        for mode in LAYOUTS:
            job = field([], data)
            if mode != "legacy":
                job["settings"]["spatial"] = mode
            record = compute(executable(), "--foreground", job)
            for image, out in zip(data, record["tests"], strict=True):
                self.assertEqual(out["signal"], signed(image))
                self.assertEqual(out["cue"], measure(out["signal"], mode))
