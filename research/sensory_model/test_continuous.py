import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw
from sensory_organization.trials import TRAIN, bank

from .model import FIELD, META, VISUAL, Model, executable, fingerprint, selection
from .retention import job
from .reversal import practice
from .samples import DEFAULT_SEED, stimulation, teaching


class Generation(TestCase):
    def test_return_has_the_same_raw_practice_as_the_electrode_protocol(self):
        aliases = {
            json.dumps(raw("still")[v, k]): bank("still")[v, k] for v in TRAIN for k in "imcxwg"
        }
        self.assertEqual(
            selection(DEFAULT_SEED, [], [], continuous=True)["timed_visual"],
            practice("SS")["config"],
        )
        for w in (0, 1):
            for mode in ("N", "M"):
                reference = job(DEFAULT_SEED, w, practice("SS" + mode * 4 + "SSSS"))
                cases = (
                    teaching(DEFAULT_SEED, w)
                    + teaching(
                        DEFAULT_SEED,
                        w ^ int(mode == "N"),
                        offset=2,
                        blocks=4,
                        alternate=mode == "M",
                    )
                    + teaching(DEFAULT_SEED, w, offset=6, blocks=4)
                )
                for x, y in zip(cases, reference["lessons"], strict=True):
                    self.assertEqual(x["effect"], y["effect"])
                    for i, (at, cue) in enumerate(
                        [(0, y["cue"]), (y["frames"][0]["at"], y["frames"][0]["cue"])]
                    ):
                        self.assertEqual(x["frames"][i]["at"], at)
                        self.assertEqual(aliases[json.dumps(x["frames"][i]["changes"])], cue)
        for args in ({"offset": -1}, {"blocks": 0}):
            with self.assertRaises(ValueError):
                teaching(11, 0, **args)


@skipUnless(executable().is_file(), "build the sensory_organization example for native tests")
class Reversal(TestCase):
    def test_repeated_continuation_matches_continuous_training_including_budgets(self):
        seed = DEFAULT_SEED
        binary = executable()
        one = teaching(seed, 0)
        two = teaching(seed, 1, offset=2, blocks=4)
        three = teaching(seed, 0, offset=6, blocks=4)
        calibration = [raw("stimuli")["bold", "h"]]
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            a = Model.fit(binary, out / "a", seed, one, calibration, continuous=True)
            b = Model.fit(binary, out / "b", seed, two, [], parent=a)
            c = Model.fit(binary, out / "c", seed, three, [], parent=b)
            full = Model.fit(
                binary, out / "full", seed, one + two + three, calibration, continuous=True
            )
            for name in (FIELD, VISUAL, META):
                self.assertEqual(fingerprint(c.folder / name), fingerprint(full.folder / name))
            probes = [
                stimulation("bold", seq, "111", [(1, -1)] * 3)
                for seq in ("wim", "gim", "w-m", "g-m")
            ]
            for m, expected in [(a, [3, 1, None, 1]), (b, [1, 3, 1, None]), (c, [3, 1, None, 1])]:
                loaded = Model.load(m.folder, binary)
                self.assertTrue(loaded.regulator and loaded.continuous)
                manifest = json.loads((m.folder / META).read_bytes())
                self.assertEqual(
                    set(manifest), {"regulator", "continuous", "format", "seed", "files"}
                )
                self.assertEqual(manifest["format"], 3)
                actual = loaded.predict(probes)
                self.assertEqual([x["motor"] for x in actual], expected)
                self.assertEqual(actual[expected.index(None)]["state"], "silent")
            with self.assertRaises(ValueError):
                Model.fit(binary, out / "bad", seed, one, [], parent=b, continuous=False)
            with self.assertRaises(ValueError):
                Model.fit(binary, out / "bad", seed, one, [], parent=b, regulator=False)
            path = b.folder / META
            path.write_text(json.dumps(json.loads(path.read_bytes()) | {"continuous": 1}))
            with self.assertRaises(ValueError):
                Model.load(b.folder, binary)
