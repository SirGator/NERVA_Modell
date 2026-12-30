"""Persist the per-electrode inhibitory clock across RGB lessons and inspect its trigger."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw

from .__main__ import setup
from .model import FIELD, META, VISUAL, Model, executable, fingerprint, selection
from .samples import DEFAULT_SEED, stimulation, teaching
from .time_gate_confirmation import designs


class FullCue(TestCase):
    def test_exact_native_settings_and_arguments(self):
        plan = designs()["copy"]["config"]
        self.assertEqual(selection(1, [], [], full_cue=True)["timed_visual"], plan)
        parser = setup()
        for args in (["train", "dir"], ["demo"], ["memory"]):
            self.assertTrue(parser.parse_args(args + ["--full-cue"]).full_cue)
        for key in ("lead22", "split22", "sweep22", "lead23", "abort1", "abort2"):
            opt = parser.parse_args(["predict", "model", "--show-timing", "--timing-test", key])
            self.assertEqual(opt.timing_test, key)
            self.assertTrue(opt.show_timing)

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_resume_and_predict_with_one_or_two_fields(self):
        seed = DEFAULT_SEED
        binary = executable()
        lessons = teaching(seed, 0)
        images = [raw("stimuli")["bold", "h"]]
        probes = [stimulation("bold", key, "111", [(0, 0)] * 3) for key in ("wim", "gim", "wyr")]
        probes.append({"frames": []})
        with TemporaryDirectory() as tmp:
            for i, options in enumerate(
                (
                    {},
                    {
                        "selective": True,
                        "retina": "dual",
                        "regional": True,
                        "question_memory": "source",
                    },
                )
            ):
                d = Path(tmp) / str(i)
                first = Model.fit(
                    binary, d / "first", seed, lessons[:48], images, full_cue=True, **options
                )
                with self.assertRaises(ValueError):
                    Model.fit(
                        binary, d / "bad", seed, lessons[48:], [], parent=first, full_cue=False
                    )
                last = Model.fit(binary, d / "last", seed, lessons[48:], [], parent=first)
                self.assertEqual(last, Model.load(last.folder, binary))
                self.assertTrue(last.full_cue and last.fragmented and last.buffered)
                self.assertEqual(last.circuit()["full_cue"], True)
                original = {f: fingerprint(last.folder / f) for f in (FIELD, VISUAL, META)}
                normal = last.predict(probes)
                self.assertTrue(any(x["electrodes"] for x in normal))
                for mode in ("lead22", "split22", "sweep22", "lead23", "abort1", "abort2"):
                    disturbed = last.predict(probes, timing_test=mode, show_timing=True)
                    clocks = [item.pop("timing") for item in disturbed]
                    self.assertEqual(clocks[-1], {"trigger_us": None, "input": [], "released": []})
                    if mode.startswith("abort"):
                        for row, s in zip(disturbed[:-1], clocks[:-1], strict=True):
                            self.assertIsNone(s["trigger_us"])
                            self.assertEqual(s["released"], [])
                            self.assertEqual(row["state"], "silent")
                    elif mode == "lead23":
                        self.assertTrue(all(c["trigger_us"] == 51 for c in clocks[:-1]))
                    else:
                        self.assertEqual(disturbed, normal)
                        for s in clocks[:-1]:
                            self.assertEqual(
                                s["trigger_us"], s["input"][4 if mode == "split22" else 3][0] + 50
                            )
                            self.assertEqual(
                                s["released"],
                                [[s["trigger_us"] + 550 + dt, 24] for dt in (0, 2400, 3600)],
                            )
                self.assertEqual(original, {f: fingerprint(last.folder / f) for f in original})
                meta = last.folder / META
                config = json.loads(meta.read_bytes())
                config.pop("full_cue")
                meta.write_text(json.dumps(config))
                with self.assertRaises(ValueError):
                    Model.load(last.folder, binary)
