"""Confirm the timing profile on reloaded RGB checkpoints, including the known failure."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw

from .__main__ import setup
from .fragments import challenge
from .model import FIELD, META, VISUAL, Model, executable, fingerprint, selection
from .samples import DEFAULT_SEED, stimulation, teaching
from .window_confirmation import designs


class Fragmented(TestCase):
    def test_dual_field_timing_preserves_the_primary_draws(self):
        a = list(range(24))
        b = list(range(202, 226))
        p = {"cue": a, "frames": [{"at": 2400, "cue": a}, {"at": 3600, "cue": a}]}
        q = {"cue": a + b, "frames": [{"at": t, "cue": a + b} for t in (2400, 3600)]}
        for mode in ("edge", "overload", "varied"):
            normal = challenge([p], 30530, mode)[0]
            paired = challenge([q], 30530, mode)[0]
            self.assertEqual(normal["cue"], paired["cue"])
            first = {d["at"]: [i for i in d["cue"] if i < 128] for d in paired["frames"]}
            self.assertEqual(
                {t: v for t, v in first.items() if v}, {d["at"]: d["cue"] for d in normal["frames"]}
            )
            extra = [i for d in paired["frames"] for i in d["cue"] if i >= 128]
            self.assertEqual(sorted(extra), sorted(b * 3))
        with self.assertRaises(ValueError):
            challenge([p | {"cue": a[:-1] + b}], 30530, "edge")

    def test_profile_matches_the_study_and_disturbance_is_optional(self):
        opts = setup().parse_args(["demo", "--fragmented", "--selective", "--timing-test", "edge"])
        self.assertTrue(opts.fragmented and opts.selective)
        self.assertEqual(opts.timing_test, "edge")
        self.assertEqual(
            selection(1, [], [], fragmented=True)["timed_visual"], designs()["joint"]["config"]
        )
        self.assertIsNone(setup().parse_args(["predict", "model"]).timing_test)

    def test_stress_changes_only_electrode_times_and_adds_an_early_group(self):
        cue = list(range(24))
        trial = {"cue": cue, "frames": [{"at": 2400, "cue": list(range(11, 35))}]}
        blank = {"cue": [], "frames": []}
        low, empty = challenge([trial, blank], 42, "varied")
        high = challenge([trial], 42, "overload")[0]
        self.assertEqual(empty, blank)
        self.assertEqual(low["frames"], high["frames"])
        self.assertTrue(1 <= len(low["cue"]) <= 12)
        self.assertEqual(len(high["cue"]), 13)
        self.assertTrue(set(low["cue"]) < set(high["cue"]))
        for group, expected in [
            (low["frames"][:3], cue),
            (low["frames"][3:], trial["frames"][0]["cue"]),
        ]:
            self.assertEqual(sorted(i for f in group for i in f["cue"]), expected)
        for test in (trial | {"cue": []}, trial | {"frames": [{"at": 2300, "cue": cue}]}):
            with self.assertRaises(ValueError):
                challenge([test], 42, "edge")
        with self.assertRaises(ValueError):
            challenge([trial], 42, "unknown")

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_resume_then_load_and_perturb_without_changing_the_saved_model(self):
        binary = executable()
        seed = DEFAULT_SEED
        exposure = [raw("stimuli")["bold", "h"]]
        lessons = teaching(seed, 0)
        probes = [
            stimulation("bold", key, "101", [(1, -1), (-1, 0), (0, 1)])
            for key in ("wim", "gim", "w-m", "g-m", "wyr")
        ]
        probes.append({"frames": []})
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            for selective in (False, True):
                base = p / str(selective)
                one = Model.fit(
                    binary,
                    base / "one",
                    seed,
                    lessons[:48],
                    exposure,
                    fragmented=True,
                    selective=selective,
                )
                with self.assertRaises(ValueError):
                    Model.fit(
                        binary, base / "bad", seed, lessons[48:], [], parent=one, fragmented=False
                    )
                model = Model.fit(binary, base / "two", seed, lessons[48:], [], parent=one)
                complete = Model.fit(
                    binary,
                    base / "all",
                    seed,
                    lessons,
                    exposure,
                    fragmented=True,
                    selective=selective,
                )
                self.assertTrue(model.buffered and model.fragmented and model.continuous)
                normal = model.predict(probes)
                self.assertEqual([x["motor"] for x in normal[:4]], [3, 1, None, 1])
                for mode in ("edge", "varied"):
                    self.assertEqual(model.predict(probes, timing_test=mode), normal)
                lost = model.predict(probes, timing_test="overload")
                self.assertTrue(all(x["state"] == "silent" and not x["electrodes"] for x in lost))
                for f in (FIELD, VISUAL, META):
                    self.assertEqual(
                        fingerprint(model.folder / f), fingerprint(complete.folder / f)
                    )
                self.assertEqual(model, Model.load(model.folder, binary))
