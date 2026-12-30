"""Run the timing study through ordinary RGB training, storage and continued learning."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw

from .__main__ import setup, tissue
from .model import FIELD, META, VISUAL, Model, executable, fingerprint, selection
from .samples import stimulation, teaching
from .timing_pairs import designs
from .timing_tissue import TimingTissue


class Settings(TestCase):
    def test_public_settings_reproduce_every_open_arm(self):
        for name, spec in designs().items():
            expected = spec["config"]
            cfg = expected["clock"]["onset"]
            setting = TimingTissue(
                parts=cfg["parts"],
                shape=cfg["shape"],
                bridges=cfg["bridges"],
                gain=cfg["suppression"]["strength"],
                learning=next(
                    (k for k in ("input", "inner", "fixed") if name.startswith(k)), "both"
                ),
            )
            self.assertEqual(
                selection(31440, [], [], timing_tissue=setting)["timed_visual"], expected
            )
            self.assertEqual(
                selection(31440, [], [], **setting.manifest())["timed_visual"], expected
            )
        with self.assertRaises(ValueError):
            selection(1, [], [], timing_tissue=setting, full_cue=True)

    def test_cli_and_stored_layout_are_strict(self):
        parser = setup()
        for args in (["train", "dir"], ["demo"], ["memory"]):
            self.assertIsNone(tissue(parser.parse_args(args)))
            with self.assertRaises(ValueError):
                tissue(parser.parse_args(args + ["--timing-shape", "layers"]))
            flags = [
                "--timing-parts",
                "6",
                "--timing-shape",
                "layers",
                "--timing-bridges",
                "3",
                "--timing-learning",
                "inner",
                "--timing-gain",
                "0.12",
            ]
            self.assertEqual(
                tissue(parser.parse_args(args + flags)), TimingTissue(6, 3, "layers", "inner", 0.12)
            )
        self.assertEqual(TimingTissue(1).bridges, 0)
        valid = TimingTissue(4).manifest()["timing_tissue"]
        for bad in (
            {"parts": True},
            {"parts": 1},
            {"parts": 5},
            {"bridges": None},
            {"bridges": 5},
            {"learning": "all"},
            {"shape": "dense"},
            {"gain": 0.099},
            {"extra": 0},
        ):
            with self.assertRaises(ValueError):
                TimingTissue.read(valid | bad)
        with self.assertRaises(ValueError):
            TimingTissue.read({"parts": 4})


@skipUnless(executable().is_file(), "build the sensory_organization example for native tests")
class Checkpoint(TestCase):
    def test_forked_exposures_separate_correct_movement_from_complete_input(self):
        seed = 31440
        images = [raw("stimuli")["bold", "h"]]
        inputs = [stimulation("bold", "wim", "111", [(0, 0)] * 3)]
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            model = Model.fit(
                executable(),
                d / "source",
                seed,
                teaching(seed, 0),
                images,
                timing_tissue=TimingTissue(4),
                regional=True,
            )
            hashes = {f: fingerprint(model.folder / f) for f in (META, FIELD, VISUAL)}
            with self.assertRaises(ValueError):
                model.flashes(model.folder)
            with self.assertRaises(ValueError):
                Model.fit(
                    executable(),
                    d / "bad",
                    seed,
                    teaching(seed, 0)[:1],
                    [],
                    parent=model,
                    timing_tissue=TimingTissue(8),
                )
            for mode in ("silent", "together", "split"):
                updated, counts = model.flashes(d / mode, mode)
                self.assertEqual(model.circuit(), updated.circuit())
                self.assertEqual(hashes[FIELD], fingerprint(updated.folder / FIELD))
                for k in ("input", "inner"):
                    self.assertEqual(counts[k]["contacts"] > 0, mode != "silent")
                    self.assertLessEqual(counts[k]["contacts"], counts[k]["updates"])
                trial = updated.predict(inputs, timing_test="lead22", show_timing=True)[0]
                self.assertEqual(trial["motor"], 1)
                clock = trial["timing"]
                self.assertEqual(clock["trigger_us"], 2368 if mode == "split" else 2173)
                self.assertTrue(clock["tissue"] and clock["inhibitory_relays"])
                interrupted = updated.predict(inputs, timing_test="abort2", show_timing=True)[0]
                self.assertEqual(interrupted["state"], "silent")
                self.assertEqual(
                    interrupted["timing"]["released"], [] if mode == "split" else [[2723, 20]]
                )
            self.assertEqual(hashes, {f: fingerprint(model.folder / f) for f in hashes})
            more = Model.fit(
                executable(), d / "more", seed, teaching(seed, 0)[:1], [], parent=updated
            )
            self.assertEqual(more.circuit(), model.circuit())
            manifest = more.folder / META
            meta = json.loads(manifest.read_bytes())
            self.assertEqual(meta["format"], 14)
            for bad in (
                {"timing_tissue": None},
                {"circuit": 12},
                {"circuit": 1},
                {"regional": False},
            ):
                manifest.write_text(json.dumps(meta | bad))
                with self.assertRaises(ValueError):
                    Model.load(more.folder, executable())

    def test_selective_dual_checkpoint_keeps_fixed_weights_and_layout(self):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            model = Model.fit(
                executable(),
                d / "first",
                31,
                teaching(31, 1)[:2],
                [raw("stimuli")["bold", "h"]],
                retina="dual",
                selective=True,
                question_memory="source",
                timing_tissue=TimingTissue(16, 2, "layers", "fixed"),
            )
            new, counts = model.flashes(d / "next")
            self.assertEqual(new.circuit(), model.circuit())
            self.assertTrue(all(v == {"updates": 0, "contacts": 0} for v in counts.values()))
            blank = new.predict([{"frames": []}], show_timing=True)[0]["timing"]
            self.assertEqual((blank["tissue"], blank["inhibitory_relays"]), ([], []))
