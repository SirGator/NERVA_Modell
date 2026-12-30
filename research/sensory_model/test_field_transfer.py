from itertools import product
from unittest import TestCase

from . import field_contrast, field_edges, field_focus
from .audit_field_contrast import ARMS, TAGS, VIEWS_ALL, patches, stimuli
from .audit_field_edges import shapes
from .audit_field_focus import render
from .audit_field_transfer import additions, moving
from .field_transfer import MODES, SEEDS, cursor, designs, extra, trial
from .glyph_inputs import ALL, VIEWS, inputs


class CursorTransfer(TestCase):
    def test_signed_edges_have_two_distinct_holes_and_do_not_cover_the_target(self):
        study = field_edges
        for n in study.SEEDS:
            h, letters, frames = study.scenes(n)
            patches = shapes(h)
            self.assertEqual(list(patches), list(study.NEW))
            left = len(letters) * len(TAGS)
            self.assertEqual(frames[:left], field_contrast.scenes(n)[2][:-3])
            for frame, (key, letter) in zip(
                frames[left:-5], product(study.NEW, letters.values()), strict=True
            ):
                image = [(p + 1279, v) for p, v in letter]
                noise = patches[key]
                self.assertEqual(len(noise), int(key[-2]))
                self.assertEqual(len(dict(frame)), len(noise) + len(image))
                self.assertEqual(dict(frame), dict(image + noise))
                for p, color in noise:
                    self.assertEqual(sum(color), 580 if key.endswith("p") else -580)
            for frame, key in zip(frames[-5:-3], ("left7p", "left8p"), strict=True):
                self.assertEqual(dict(frame), dict(patches[key]))
        for parts in (("bad", 7, 1), ("top", 9, 1), ("top", 8, 0)):
            with self.assertRaises(ValueError):
                study.patch(h, *parts)

    def test_signed_contrast_panels_match_independent_cursor_and_border_geometry(self):
        study = field_contrast
        self.assertEqual(list(study.PANEL), VIEWS_ALL)
        self.assertEqual(study.MODES, TAGS)
        self.assertEqual(set(study.designs()), set(ARMS))
        for n, (source, view) in enumerate(VIEWS_ALL):
            clean, moving, cursor_frame = stimuli(source, view)
            exposure, still, frames = study.scenes(n)
            self.assertEqual(dict(exposure), dict(cursor_frame))
            self.assertEqual(list(clean), list(still))
            noise = patches(cursor_frame)
            for mode in study.SIDES:
                self.assertEqual(len(noise[mode]), 8)
                self.assertTrue(all(rgb == [206] * 3 for _, rgb in noise[mode]))
            for image, (mode, symbol) in zip(frames[:-3], product(TAGS, clean), strict=True):
                original = moving if mode.startswith("move") else clean
                delta = 0 if mode == "still" else 1 - 1280
                expected = [(p + delta, c) for p, c in original[symbol]] + noise[mode]
                self.assertEqual(dict(image), dict(expected))
                self.assertEqual(len(image), len(dict(expected)))
            self.assertEqual(dict(frames[-3]), dict(noise["square"]))
            self.assertEqual(frames[-2:], [[], frames[0]])
            spec = study.designs()["selected"]
            with self.assertRaises(ValueError):
                study.trial(n, spec | {"images": "changed"})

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
