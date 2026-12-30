"""Motor selectivity in a newly opened, still trainable raw sensory model."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw
from sensory_organization.trials import bank

from .model import FIELD, META, VISUAL, Model, executable, fingerprint, selection
from .samples import DEFAULT_SEED, stimulation, teaching
from .selectivity import designs, request


class SelectiveCircuit(TestCase):
    def test_selective_preset_and_study_use_the_same_training_and_retrieval_settings(self):
        for w in (0, 1):
            ref = request(DEFAULT_SEED, w, designs()["output"])
            self.assertEqual(
                selection(DEFAULT_SEED, ref["lessons"], ref["probes"], selective=True), ref
            )
        self.assertNotIn("retrieval", selection(DEFAULT_SEED, [], [], continuous=True))

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_raw_queries_cannot_write_back_to_sensory_or_motor_memory(self):
        seed = DEFAULT_SEED
        binary = executable()
        one = teaching(seed, 0)
        exposure = [raw("stimuli")["bold", "h"]]
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            model = Model.fit(binary, out / "state", seed, one, exposure, selective=True)
            data = json.loads((model.folder / META).read_bytes())
            self.assertEqual(data["format"], 4)
            self.assertIs(data["selective"], True)
            loaded = Model.load(model.folder, binary)
            self.assertTrue(loaded.regulator and loaded.continuous and loaded.selective)
            test = [
                stimulation("bold", key, "101", [(1, -1), (-1, 0), (0, 1)])
                for key in ("wim", "gim", "wri", "gri", "wyr", "w-m")
            ]
            votes = loaded.predict(test)
            self.assertEqual([x["motor"] for x in votes], [3, 1, None, 3, None, None])
            for i, k in [(2, "r"), (4, "y"), (5, "-")]:
                self.assertEqual(votes[i]["state"], "silent")
                self.assertEqual(votes[i]["electrodes"], list(bank("still")["bold", k]))
            self.assertEqual(votes, loaded.predict(test[::-1])[::-1])
            resumed = Model.fit(binary, out / "later", seed, one[:3], [], parent=loaded)
            full = Model.fit(binary, out / "full", seed, one + one[:3], exposure, selective=True)
            for name in (FIELD, VISUAL, META):
                self.assertEqual(
                    fingerprint(resumed.folder / name), fingerprint(full.folder / name)
                )
            self.assertEqual(Model.load(model.folder, binary), loaded)
            with self.assertRaises(ValueError):
                Model.fit(binary, out / "invalid", seed, one, [], parent=loaded, selective=False)
            (model.folder / META).write_text(json.dumps(data | {"selective": False}))
            with self.assertRaises(ValueError):
                Model.load(model.folder, binary)
