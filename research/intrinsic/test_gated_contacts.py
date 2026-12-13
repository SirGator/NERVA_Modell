import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from . import gated_contacts as g


class GatedTest(unittest.TestCase):
    def setUp(self):
        self.blank = np.zeros((7,7), np.int16)
        self.glyph = self.blank.copy()
        self.glyph[3,3] = 100
        self.fields = g.patterns(self.blank, self.glyph)
        self.examples = {"a":self.fields, **{letter:[] for letter in g.base.FOCUS}}

    def origin(self):
        path = g.live.LivePathway()
        path.last = self.blank
        path.model = g.evidence.Guarded()
        path.model.step(self.fields, 0)
        path.spikes[0] = 7
        return path

    def test_exact_cancellation_distinguishes_all_three_updates(self):
        actual = self.origin()
        restored, ungated = g.controls(actual)
        counts = actual.spikes.copy()
        initial = g.ref.snapshot(actual, self.examples, counts)
        result, replacement = g.step(actual, restored, ungated, self.blank, ["a"], self.glyph)
        self.assertEqual(result["active"], [])
        self.assertEqual(replacement, self.fields)
        self.assertIsNone(result["confirmed"])
        self.assertEqual(result["drive"][0], -16*len(self.fields)-128)
        for path, weight in ((actual,1), (restored,2), (ungated,0)):
            self.assertTrue(np.all(path.model.w[0,self.fields] == weight))
            self.assertEqual(path.model.copies, ["a"])
            self.assertEqual(path.hits, 0)
        end = g.endpoint(actual, restored, ungated, initial, self.examples, counts, "state")
        self.assertEqual(end["original"]["correct"], ["a"])
        self.assertEqual(end["alternative"]["correct"], ["a"])
        self.assertEqual(end["ungated"]["correct"], [])
        self.assertEqual(end["ungated_comparison"]["lost"], ["a"])
        self.assertEqual(end["ungated_mask"], len(self.fields))
        self.assertNotIn("skip_empty", end)

    def test_replacement_is_empty_when_only_external_backspace_changed_screen(self):
        actual = self.origin()
        restored, ungated = g.controls(actual)
        obs, replacement = g.step(actual, restored, ungated, self.glyph, ["a"], self.blank)
        self.assertEqual(replacement, [])
        self.assertIs(obs["confirmed"], False)
        self.assertEqual(obs["up"], len(self.fields))
        np.testing.assert_array_equal(actual.model.w, ungated.model.w)
        self.assertTrue(np.all(restored.model.w[0,self.fields] == 1))
        self.assertEqual(restored.hits, len(self.fields))
        self.assertEqual(restored.model.copies, ["a"])

    def test_pause_no_learning_and_next_pattern_uses_actual_image(self):
        actual = self.origin()
        restored, ungated = g.controls(actual)
        old = actual.model.w.copy()
        result, _ = g.step(actual, restored, ungated, self.glyph, [], self.blank)
        self.assertEqual(result["fired"], [0])
        for path in (actual, restored, ungated):
            np.testing.assert_array_equal(path.model.w, old)
            self.assertEqual(path.model.copies, [])
            self.assertEqual(path.spikes[0], 8)
        obs, replacement = g.step(actual, restored, ungated, self.blank, ["a"])
        self.assertEqual(replacement, g.patterns(self.glyph, self.blank))
        self.assertEqual(obs["active"], replacement)
        self.assertTrue(all(i >= 512 for i in replacement))
        for path in (restored, ungated):
            np.testing.assert_array_equal(path.model.w, actual.model.w)
            np.testing.assert_array_equal(path.model.on, actual.model.on)

    def test_continuous_two_blocks_including_final_copy(self):
        """Erase each synthetic glyph before the next observation, including slot 16."""
        source = self.origin()
        pending, rows = [], []
        for i in range(136):
            episode, slot = divmod(i, 17)
            response = source.sample(self.blank, pending)
            ticks = [dict(copy=[j == 0 and pending == [key] for key in g.k.PORTS],
                          relay=[int(1 <= j <= 8 and p in response["fired"]) for p in range(g.live.K)])
                     for j in range(32)]
            role = "observe" if slot < 6 else "own" if slot < 16 else "feedback"
            sent = ["a"] if slot in g.ref.SLOTS else []
            task = g.base.TASKS[episode]
            rows.append(dict(i=i, trial=episode, episode=episode, task=task, slot=slot, role=role, arm="erase",
                             external=g.base.demonstration(task%2, slot) if role == "observe" else [],
                             executed=pending, sent=sent, perturb=["backspace"] if sent else [],
                             image="blank", sensor="blank", after="glyph" if sent else "blank",
                             net=dict(local=dict(response,coupled=True), bins=ticks, keys=sent)))
            pending = sent
        parts = [dict(part=j, first=68*j, count=68, previous=[], pending=[], binary="coupled/balanced",
                      tick=g.ref.START+68*32*j, old="start.nvm" if not j else "mid", before="digest",
                      save="mid" if not j else "end", after="digest") for j in (0,1)]
        audit = dict(endpoints={key:dict(sha256="digest") for key in ("mid","end")})
        with patch.object(g.evidence, "field", return_value=self.origin()), \
                patch.object(g.journal, "fingerprint", return_value="digest"), \
                patch.object(g, "raster", return_value=self.blank), \
                patch.object(g, "after_grid", return_value=self.glyph), \
                patch.object(g.live, "check_state") as check:
            result = g.branch(Path("synthetic"), parts, "erase", rows, audit, "digest", self.examples)
        self.assertEqual(check.call_count, 2)
        self.assertEqual(len(result["timeline"]), 136)
        self.assertEqual(result["totals"]["cancelled"]["just_before"], 32)
        self.assertEqual(result["totals"]["cancelled"]["direct_losses"], 0)
        self.assertEqual(result["totals"]["all"]["pauses"], 48)
        self.assertEqual(result["effects"][-1]["arrival"], 16)
        for name, n in (("4",16), ("8",32)):
            end = result["endpoints"][name]
            self.assertEqual(end["original"]["copies"]["a"], n)
            self.assertEqual(end["original"]["hits"], 1)
            self.assertEqual(end["ungated"]["hits"], 0)
            self.assertEqual(end["alternative"]["per_port"]["a"]["strengths"][4], len(self.fields))


if __name__ == "__main__":
    unittest.main()
