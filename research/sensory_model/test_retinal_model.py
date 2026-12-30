"""Persist the measurement, calibration, support and timing on real RGB changes."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw

from .__main__ import setup
from .glyph_roles import calibration
from .model import FIELD, META, VISUAL, Model, executable, field, fingerprint, selection
from .retina import LEVELS, RETINAS
from .retinal_span import designs
from .samples import DEFAULT_SEED, stimulation, teaching


class Presets(TestCase):
    def test_retinal_presets_match_the_frozen_experiments(self):
        for key, (low, high) in LEVELS.items():
            calibrated = calibration()["legacy" if key == "local" else key]
            self.assertEqual((low, high), (calibrated["low"], calibrated["high"]))
        for key in RETINAS:
            opts = setup().parse_args(["demo", "--retina", key, "--pixels", "8"])
            self.assertEqual((opts.retina, opts.pixels), (key, 8))
            family = "paired" if key == "supported" else key
            config = selection(1, [], [], retina=key)["timed_visual"]
            self.assertEqual((config["low"], config["high"]), LEVELS[family])
            self.assertIn("maintenance", config)
            self.assertEqual(
                config["regulator"],
                selection(1, [], [], continuous=True)["timed_visual"]["regulator"],
            )
            self.assertEqual(
                selection(1, [], [], selective=True, retina=key),
                selection(1, [], [], selective=True),
            )
        self.assertEqual(field([], [], retina="local"), field([], []))
        wide = field([], [], retina="supported")["settings"]
        self.assertEqual(wide["support"], designs()["wide"]["support"])
        self.assertEqual(wide["alignment"]["veto"], designs()["wide"]["veto"])
        with self.assertRaises(ValueError):
            field([], [], retina="bad")

    def test_distractors_are_in_the_image_and_leave_silence_untouched(self):
        args = ("bold", "wi-", "100", [(0, 0)] * 3)
        base = stimulation(*args)
        added = stimulation(*args, pixels=8)
        for i in [0, 1]:
            pixels = added["frames"][i]["changes"]
            self.assertEqual(pixels[:-8], base["frames"][i]["changes"])
            self.assertEqual(pixels[-8:], added["frames"][0]["changes"][-8:])
        self.assertEqual(added["frames"][2]["changes"], [])
        for n in (False, -1, 10):
            with self.assertRaises(ValueError):
                stimulation(*args, pixels=n)

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_resume_keeps_retina_and_recovers_motion_after_eight_extra_pixels(self):
        binary = executable()
        seed = DEFAULT_SEED
        lessons = teaching(seed, 0)
        images = [raw("stimuli")["bold", "h"]]
        arm = {"retina": "supported", "fragmented": True}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            initial = Model.fit(binary, root / "first", seed, lessons[:48], images, **arm)
            model = Model.fit(binary, root / "second", seed, lessons[48:], [], parent=initial)
            full = Model.fit(binary, root / "full", seed, lessons, images, **arm)
            self.assertEqual(model.retina, "supported")
            self.assertTrue(model.fragmented and model.continuous)
            cases = [
                ("bold", k, "111", [(1, -1), (-1, 0), (0, 1)])
                for k in ("wim", "gim", "w-m", "g-m", "wyr")
            ]
            normal = model.predict([stimulation(*c) for c in cases])
            observed = Model.load(model.folder, binary).predict(
                [stimulation(*c, pixels=8) for c in cases], timing_test="edge"
            )
            self.assertEqual(observed, normal)
            self.assertTrue(all(v["electrodes"] for v in normal[:2]))
            for name in (FIELD, VISUAL, META):
                self.assertEqual(fingerprint(model.folder / name), fingerprint(full.folder / name))
            with self.assertRaises(ValueError):
                Model.fit(
                    binary, root / "wrong", seed, lessons[48:], [], parent=initial, retina="paired"
                )
            data = json.loads((full.folder / META).read_bytes())
            self.assertEqual((data["format"], data["circuit"], data["retina"]), (9, 7, "supported"))
            for changes in ({"circuit": 1}, {"retina": "invalid"}, {"circuit": 3}, {"format": 7}):
                (full.folder / META).write_text(json.dumps(data | changes))
                with self.assertRaises(ValueError):
                    Model.load(full.folder, binary)
