from unittest import TestCase

from . import field_focus
from .audit_field_focus import render
from .audit_field_transfer import additions, moving
from .field_transfer import MODES, SEEDS, cursor, designs, extra, trial
from .glyph_inputs import ALL, VIEWS, inputs


class CursorTransfer(TestCase):
    def test_focus_reconstructs_both_kinds_of_extra_pixels_and_real_overhang(self):
        for view in VIEWS:
            for m in field_focus.MODES:
                for k, letter in inputs()[view].items():
                    picture = field_focus.scene(view, k, m)
                    original, target, noise, _ = render(letter, m)
                    self.assertEqual(dict(picture), dict(original))
                    self.assertEqual(len(picture), len(dict(picture)))
                    self.assertTrue(set(target).isdisjoint(noise))
                    self.assertEqual(len(target), sum(rgb[0] >= 48 for p, rgb in letter))
                    if m == "outside":
                        self.assertTrue(all((p - 1) % 1280 < 382 for p in target))

    def test_move_without_an_active_sign_and_reconstruct_each_rgb_value(self):
        for v in VIEWS:
            source = dict(cursor(v, ""))
            self.assertEqual(len(source), 640)
            for letter in ALL:
                stimulus = dict(cursor(v, letter))
                self.assertEqual(stimulus, dict(moving(inputs()[v][letter])))
                difference = {p: stimulus.get(p, [0])[0] - c[0] for p, c in source.items()}
                self.assertEqual(
                    {p: x for p, x in difference.items() if x},
                    {p: c[0] for p, c in inputs()[v][letter]},
                )

    def test_paired_perturbations_and_matched_training(self):
        groups = designs()
        for mode in MODES:
            self.assertEqual(additions(mode), [(p + 1) * (rgb[0] // 255) for p, rgb in extra(mode)])
        for n in SEEDS:
            original = trial(n, groups["wide"])
            self.assertEqual(len(original["tests"]), len(MODES) * len(ALL) + 2)
            for k, setting in groups.items():
                measured = trial(n, setting)
                self.assertEqual(original["tests"], measured["tests"])
                self.assertEqual(original["exposure"] == measured["exposure"], k != "printed")
