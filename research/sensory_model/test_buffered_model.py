"""Persist the timing circuit, including its combination with a selective motor readout."""

import json
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw

from .__main__ import execute, setup
from .model import FIELD, META, VISUAL, Model, executable, fingerprint, selection
from .pacing import CLOCK, variant
from .samples import DEFAULT_SEED, stimulation, teaching


class Buffered(TestCase):
    def test_preset_does_not_change_the_training_schedule(self):
        ref = variant(CLOCK)["config"]
        self.assertEqual(selection(77, [], [], buffered=True)["timed_visual"], ref)
        self.assertNotIn("clock", selection(77, [], [], continuous=True)["timed_visual"])
        self.assertEqual(
            selection(77, [], [], buffered=True, selective=True)["timed_visual"],
            ref | {"low": 0.042, "high": 0.09},
        )

    def test_cli_changes_only_physical_arrival_times(self):
        p = setup()
        ref = execute(p.parse_args(["sample", "wim"]))[0]
        delayed = execute(
            p.parse_args(["sample", "wim", "--offset-first=400", "--offset-second=-400"])
        )[0]
        self.assertEqual([x["at"] for x in delayed["frames"]], [0, 2800, 3200])
        self.assertEqual(
            [x["changes"] for x in ref["frames"]], [x["changes"] for x in delayed["frames"]]
        )
        for shifts in ((-2101, 0), (0, 6401), (901, 0), (False, 0)):
            with self.assertRaises(ValueError):
                stimulation("bold", "wim", "111", [(0, 0)] * 3, delays=shifts)
        options = p.parse_args(["train", "model", "--selective", "--buffered"])
        self.assertTrue(options.buffered and options.selective)

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_timing_survives_reload_and_continuation_without_retiming_on_the_host(self):
        seed = DEFAULT_SEED
        binary = executable()
        one = teaching(seed, 0)
        exposure = [raw("stimuli")["bold", "h"]]
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            for selective in (False, True):
                code = str(int(selective))
                base = Model.fit(
                    binary,
                    out / ("a" + code),
                    seed,
                    one[:48],
                    exposure,
                    buffered=True,
                    selective=selective,
                )
                model = Model.fit(binary, out / ("b" + code), seed, one[48:], [], parent=base)
                whole = Model.fit(
                    binary,
                    out / ("c" + code),
                    seed,
                    one,
                    exposure,
                    buffered=True,
                    selective=selective,
                )
                for name in (FIELD, VISUAL, META):
                    self.assertEqual(
                        fingerprint(model.folder / name), fingerprint(whole.folder / name)
                    )
                model = Model.load(model.folder, binary)
                self.assertEqual(
                    json.loads((model.folder / META).read_bytes())["format"], 5 + int(selective)
                )
                self.assertTrue(model.buffered and model.continuous and model.regulator)
                self.assertEqual(model.selective, selective)
                with self.assertRaises(ValueError):
                    Model.fit(
                        binary, out / "invalid", seed, one[:1], [], parent=model, buffered=False
                    )
                keys = ("wim", "gim", "w-m", "g-m", "wri", "gri", "wyr")
                tests = [
                    stimulation("bold", k, "101", [(1, -1), (-1, 0), (0, 1)], delays=t)
                    for t in [(0, 0), *product((-400, 400), repeat=2)]
                    for k in keys
                ]
                y = model.predict(tests)
                self.assertEqual([v["motor"] for v in y[:4]], [3, 1, None, 1])
                self.assertEqual(y, y[: len(keys)] * 5)
                if selective:
                    self.assertEqual([v["state"] for v in y[4:7]], ["silent", "active", "silent"])
                self.assertEqual(model.predict([{"frames": []}])[0]["state"], "silent")
