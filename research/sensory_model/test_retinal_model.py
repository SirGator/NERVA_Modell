"""Persist the measurement, calibration, support and timing on real RGB changes."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw

from .__main__ import setup
from .dual_transfer import designs as dual
from .field_contrast import designs as contrast
from .field_edges import designs as edges
from .field_focus import designs as focus
from .glyph_roles import calibration
from .model import FIELD, META, VISUAL, Model, executable, field, fingerprint, selection
from .retina import CONTRAST, DUAL, EDGES, FOCUSED, LEVELS, RETINAS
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
            family = key if key in LEVELS else "paired"
            config = selection(1, [], [], retina=key)["timed_visual"]
            self.assertEqual((config["low"], config["high"]), LEVELS[family])
            self.assertIn("maintenance", config)
            self.assertEqual(
                config["regulator"],
                selection(1, [], [], continuous=True)["timed_visual"]["regulator"],
            )
            expected = selection(1, [], [], selective=True)
            settings = field([], [], retina=key)["settings"]
            if key in DUAL:
                self.assertTrue(settings.pop("secondary_local"))
                expected["timed_visual"]["dual"] = dual()["selected"]["config"]["dual"]
                expected["retrieval"]["code"] *= 0.5
                self.assertEqual(config["dual"], expected["timed_visual"]["dual"])
            if key in FOCUSED:
                spec = focus()["matched"]
                self.assertEqual(settings["support"]["focus"], spec["focus"])
                self.assertEqual(settings["alignment"]["veto"], spec["veto"])
            if key in CONTRAST:
                design = edges if key in EDGES else contrast
                self.assertEqual(settings["support"]["contrast"], design()["selected"]["contrast"])
            else:
                self.assertNotIn("contrast", settings.get("support", {}))
            self.assertEqual(selection(1, [], [], selective=True, retina=key), expected)
        self.assertEqual(field([], [], retina="local"), field([], []))
        wide = field([], [], retina="supported")["settings"]
        self.assertEqual(wide["support"], designs()["wide"]["support"])
        self.assertEqual(wide["alignment"]["veto"], designs()["wide"]["veto"])
        with self.assertRaises(ValueError):
            field([], [], retina="bad")

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_contrast_preserves_mixed_still_motion_and_empty_targets_after_resume(self):
        self.mixed_motions("dual-contrast")

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_directional_surround_also_works_in_a_saved_circuit(self):
        self.mixed_motions("dual-edges")

    def mixed_motions(self, retina):
        seed = DEFAULT_SEED
        lessons = teaching(seed, 0)
        images = [raw("stimuli")["bold", "h"]]
        cases = [
            ("bold", k, m, [(1, -1), (-1, 0), (0, 1)])
            for m in ("000", "011", "101", "111")
            for k in ("wim", "gim", "w-m", "g-m", "wyr")
        ]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            opts = {"retina": retina, "fragmented": True}
            first = Model.fit(executable(), root / "first", seed, lessons[:48], images, **opts)
            second = Model.fit(executable(), root / "second", seed, lessons[48:], [], parent=first)
            full = Model.fit(executable(), root / "full", seed, lessons, images, **opts)
            for name in (FIELD, VISUAL, META):
                self.assertEqual(fingerprint(second.folder / name), fingerprint(full.folder / name))
            clean = full.predict([stimulation(*c) for c in cases])
            self.assertEqual([x["motor"] for x in clean[:4]], [3, 1, None, 1])
            self.assertEqual(clean, clean[:5] * 4)
            loaded = Model.load(second.folder, executable())
            self.assertEqual(loaded.retina, retina)
            self.assertEqual(
                loaded.predict(
                    [stimulation(*c, pixels=8, near=True) for c in cases], timing_test="edge"
                ),
                clean,
            )
            with self.assertRaises(ValueError):
                Model.fit(
                    executable(),
                    root / "wrong",
                    seed,
                    lessons[:48],
                    [],
                    parent=loaded,
                    retina="dual-focused",
                )

    def test_distractors_are_in_the_image_and_leave_silence_untouched(self):
        args = ("bold", "wi-", "100", [(0, 0)] * 3)
        base = stimulation(*args)
        added = stimulation(*args, pixels=8)
        for i in [0, 1]:
            pixels = added["frames"][i]["changes"]
            self.assertEqual(pixels[:-8], base["frames"][i]["changes"])
            self.assertEqual(pixels[-8:], added["frames"][0]["changes"][-8:])
        self.assertEqual(added["frames"][2]["changes"], [])
        self.assertEqual(
            len(stimulation(*args, pixels=17)["frames"][0]["changes"]),
            len(base["frames"][0]["changes"]) + 17,
        )
        for n in (False, -1, 18):
            with self.assertRaises(ValueError):
                stimulation(*args, pixels=n)
        with self.assertRaises(ValueError):
            stimulation(*args, near=True)
        with self.assertRaises(ValueError):
            stimulation("bold", "wi-", "111", [(-345, 0)] * 3, near=True, pixels=2)
        for v in ("base", "bold", "font", "joint", "move", "zoom", "zoom2"):
            for dx, dy in [(0, 0), (1, -1), (-1, 1)]:
                frames = stimulation(v, "im-", "110", [(dx, dy)] * 3, near=True, pixels=8)["frames"]
                for item in frames[:2]:
                    pixels = item["changes"]
                    self.assertEqual(len({p for p, _ in pixels}), len(pixels))
                    self.assertEqual(
                        min(p % 1280 for p, _ in pixels[:-8]),
                        1 + max(p % 1280 for p, _ in pixels[-8:]),
                    )
                self.assertEqual(frames[2]["changes"], [])

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_dual_probes_resume_with_separate_electrodes_and_unchanged_timing(self):
        binary = executable()
        seed = DEFAULT_SEED
        lessons = teaching(seed, 0)
        images = [raw("stimuli")["bold", "h"]]
        arm = {"retina": "dual-focused", "fragmented": True}
        cases = [
            ("bold", k, "111", [(1, -1), (-1, 0), (0, 1)])
            for k in ("wim", "gim", "w-m", "g-m", "wyr")
        ]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = Model.fit(binary, root / "first", seed, lessons[:48], images, **arm)
            model = Model.fit(binary, root / "second", seed, lessons[48:], [], parent=first)
            full = Model.fit(binary, root / "full", seed, lessons, images, **arm)
            for name in (FIELD, VISUAL, META):
                self.assertEqual(fingerprint(model.folder / name), fingerprint(full.folder / name))
            normal = model.predict([stimulation(*c) for c in cases])
            self.assertEqual([x["motor"] for x in normal[:4]], [3, 1, None, 1])
            for i in [0, 1, 3, 4]:
                e = normal[i]["electrodes"]
                self.assertEqual(len(e), 48)
                self.assertEqual(sum(j < 128 for j in e), 24)
                self.assertEqual(sorted(set(e)), e)
            self.assertEqual(normal[2]["electrodes"], [])
            self.assertEqual(
                Model.load(full.folder, binary).predict(
                    [stimulation(*c, pixels=8, near=True) for c in cases], timing_test="edge"
                ),
                normal,
            )
            data = json.loads((full.folder / META).read_bytes())
            for key in ["dual", "focused"]:
                (full.folder / META).write_text(json.dumps(data | {"retina": key}))
                with self.assertRaises(ValueError):
                    Model.load(full.folder, binary).predict([stimulation(*cases[0])])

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
