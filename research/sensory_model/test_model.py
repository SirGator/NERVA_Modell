"""Protocol invariants plus a native two-process checkpoint round trip."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from sensory_organization.foreground import raw
from sensory_organization.selection import exercises
from sensory_organization.trials import TRAIN, bank

from .model import FIELD, META, VISUAL, Model, decode, executable, fingerprint, validate
from .samples import DEFAULT_SEED, panel, stimulation, teaching


class Records(TestCase):
    def test_instruction_and_correct_motor_are_never_probe_fields(self):
        for bad in (
            [{"frames": [], "effect": None}],
            [{"frames": [], "world": 0}],
            [{"frames": [{"at": 0, "changes": [], "letter": "i"}]}],
            [{"frames": [{"at": t, "changes": []} for t in (2400, 0)]}],
            [{"frames": [{"at": False, "changes": []}]}],
        ):
            with self.assertRaises(ValueError):
                validate(bad, False)
        for k in (4, -1, True, "1"):
            with self.assertRaises(ValueError):
                validate([{"frames": [], "effect": k}], True)
        validate([{"frames": [], "effect": None}], True)

    def test_raw_training_agrees_with_the_earlier_electrode_protocol(self):
        aliases = {
            json.dumps(raw("still")[v, k]): bank("still")[v, k] for v in TRAIN for k in "imcxwg"
        }
        for w in range(2):
            data = teaching(DEFAULT_SEED, w)
            earlier = exercises(
                DEFAULT_SEED,
                w,
                {"program": "SS", "vary_question": True, "prefix": 2400, "lag": 1200},
                [],
            )
            self.assertEqual(len(data), 96)
            for x, y in zip(data, earlier, strict=True):
                a, b = x["frames"]
                self.assertEqual(
                    y,
                    {
                        "cue": aliases[json.dumps(a["changes"])],
                        "frames": [{"at": b["at"], "cue": aliases[json.dumps(b["changes"])]}],
                        "effect": x["effect"],
                        "frozen": False,
                    },
                )

    def test_all_192_trials_have_no_target_and_silence_differs_from_a_tie(self):
        items = [x[2] for x in panel("bold")]
        validate(items, False)
        self.assertEqual(len(items), 192)
        self.assertEqual(len({json.dumps(x) for x in items}), 192)
        self.assertEqual(decode(0)["state"], "silent")
        self.assertEqual(decode((1 << 608) | (1 << 616))["state"], "tie")
        self.assertEqual(decode((1 << 609) | (1 << 608) | (1 << 616))["motor"], 0)


@skipUnless(executable().is_file(), "build the sensory_organization example for native tests")
class Checkpoints(TestCase):
    def test_restored_selection_runs_without_teaching_and_keeps_the_parent(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = root / "model"
            b = root / "second"
            binary = executable()
            data = teaching(DEFAULT_SEED, 0)
            model = Model.fit(binary, a, DEFAULT_SEED, data, [raw("stimuli")["bold", "h"]])
            self.assertEqual({p.name for p in a.iterdir()}, {META, VISUAL, FIELD})
            self.assertEqual(set(json.loads((a / META).read_bytes())), {"format", "seed", "files"})
            before = [fingerprint(a / p) for p in (META, VISUAL, FIELD)]
            trial = stimulation("bold", "wim", "101", [(1, -1), (-1, 0), (0, 1)])
            alt = stimulation("bold", "gim", "010", [(0, 1), (0, -1), (-1, 1)])
            blank = {"frames": []}
            r = Model.load(a, binary).predict([trial, alt, blank, trial])
            self.assertEqual([x["motor"] for x in r], [3, 1, None, 3])
            self.assertEqual(r[0], r[3])
            self.assertEqual(r[0]["electrodes"], list(bank("still")["bold", "i"]))
            self.assertEqual(r[1]["electrodes"], list(bank("still")["bold", "m"]))
            with self.assertRaises(ValueError):
                Model.fit(binary, a, DEFAULT_SEED, data, [], parent=model)
            next_model = Model.fit(binary, b, DEFAULT_SEED, data[:12], [], parent=model)
            self.assertEqual(fingerprint(b / FIELD), fingerprint(a / FIELD))
            self.assertNotEqual(fingerprint(b / VISUAL), fingerprint(a / VISUAL))
            self.assertEqual(next_model.predict([blank])[0]["state"], "silent")
            self.assertEqual([fingerprint(a / p) for p in (META, VISUAL, FIELD)], before)
            (b / FIELD).write_bytes(b"damaged")
            with self.assertRaises(ValueError):
                Model.load(b, binary)
