from copy import deepcopy
import unittest

import numpy as np

from . import interference_contacts as c


def event(*, sent=("a",), start=True, known=True, retained=False, before="x", immediate="y",
          now="x", fields=(), effect=tuple(range(8)), disturbed=True):
    previous = dict(trial=0, role="own", sent=list(sent), slot=15, image=before, after=immediate,
                    perturb=["backspace"] if disturbed else [])
    row = dict(i=16, slot=16, trial=0, executed=list(sent), image=now, episode=0)

    def probe(flag):
        return dict(correct=["a"] if flag else [], letters={"a":dict(drive=8 if flag else -120)})

    return c.effect(previous, row, list(fields), list(effect), probe(start), probe(known), probe(retained),
                    {"a":list(range(8))})


class InterferenceTest(unittest.TestCase):
    def test_intervention_records_use_next_input_including_pauses(self):
        rows, records = [], []
        for i in range(136):
            trial, slot = divmod(i,17)
            perturb = ["backspace"] if slot in c.SLOTS else []
            sent = ["a"] if slot == 15 else []
            rows.append(dict(i=i, trial=trial, slot=slot, episode=trial, arm="erase", perturb=perturb,
                             sent=sent, executed=rows[-1]["sent"] if rows else [], image="blank",
                             after="typed" if sent else "blank", captured=i*10+2, t=i*10))
            if perturb:
                records.append(dict(i=i, trial=trial, slot=slot, episode=trial, own=sent,
                                    before=rows[-1]["after"], after="blank", changed=bool(sent),
                                    down=i*10+3, up=i*10+5))
        c.check_interference(rows, records)
        for bad in (dict(own=["backspace"]), dict(after="typed"), dict(changed=False),
                    dict(down=records[-1]["up"])):
            with self.assertRaises(ValueError):
                c.check_interference(rows, records[:-1]+[dict(records[-1], **bad)])

    def test_schedule_including_pause_and_feedback(self):
        for arm in c.ARMS:
            for slot in range(6,17):
                last = slot == 16
                row = dict(arm=arm, episode=0, slot=slot, task=8, sent=[], external=[],
                           role="feedback" if last else "own", executed=["a"] if last else [],
                           net=dict(keys=["z"] if last else []))
                row["perturb"] = ["backspace"] if slot in (6,9,12,15) and arm == "erase" else []
                c.validate(row, arm, slot, row["executed"])
                row["perturb"] = [] if row["perturb"] else ["backspace"]
                with self.assertRaises(ValueError):
                    c.validate(row, arm, slot, row["executed"])

    def test_pixel_cancellation_is_stricter_than_an_empty_code(self):
        cancelled = event()
        alias = event(now="x-same-features")
        blank = event(immediate="x", effect=())
        pause = event(sent=(), immediate="x", now="z", effect=(), fields=(4,))
        self.assertTrue(cancelled["cancelled"])
        self.assertTrue(cancelled["immediate_matched"])
        self.assertFalse(cancelled["matched"])
        self.assertTrue(alias["empty"])
        self.assertFalse(alias["cancelled"])
        self.assertFalse(blank["cancelled"])
        self.assertFalse(pause["cancelled"])
        counts = c.totals([cancelled,alias,blank,pause])
        self.assertEqual((counts["cancelled_copies"], counts["copies"], counts["pauses"]), (1,3,1))
        self.assertEqual((counts["empty"], counts["visible"], counts["unseen"]), (3,2,1))
        with self.assertRaises(ValueError):
            event(fields=(4,))

    def test_initial_and_immediate_recognition_are_distinct(self):
        counts = c.totals([event(), event(known=False), event(start=False,retained=True),
                           event(known=False,retained=True), event(sent=("ret",), known=False, start=False)])
        self.assertEqual(counts["initially_correct"], 3)
        self.assertEqual(counts["still_initial"], 1)
        self.assertEqual(counts["just_before"], 2)
        self.assertEqual(counts["still_correct"], 1)
        self.assertEqual(counts["direct_losses"], 1)
        self.assertEqual(counts["direct_gains"], 1)
        self.assertEqual(counts["other"], {"ret":1})

    def test_same_sensory_readout_but_different_updates(self):
        fields = list(range(8))
        actual = c.live.LivePathway()
        actual.model.step(fields, 0)
        corrected, skipped = deepcopy(actual), deepcopy(actual)
        responses = [c.intervention(actual, [], ["a"]),
                     c.intervention(corrected, [], ["a"], replace=fields),
                     c.intervention(skipped, [], ["a"], skip_empty=True)]
        self.assertEqual(responses[0], responses[1])
        self.assertEqual(responses[0], responses[2])
        self.assertEqual(responses[0]["drive"][0], -256)
        for path, weight in zip((actual, corrected, skipped), (0,2,1), strict=True):
            self.assertTrue(np.all(path.model.w[0,fields] == weight))
            self.assertEqual(path.model.copies, ["a"])
            self.assertFalse(path.used.any())
            output = c.intervention(path, fields, [])
            self.assertEqual(output["fired"], [0] if weight else [])
            self.assertEqual(path.hits, 8 if weight else 0)

    def test_empty_replacement_is_not_ignored_and_pause_never_learns(self):
        path = c.live.LivePathway()
        fields = list(range(8))
        path.model.step(fields, 0)
        c.intervention(path, fields, [], replace=[12])
        self.assertTrue(path.model.on[0,0])
        self.assertEqual(path.model.copies, [])
        c.intervention(path, fields, ["a"], replace=[])
        self.assertFalse(path.model.on.any())
        self.assertEqual(path.model.copies, ["a"])
        self.assertEqual(path.hits, 16)
        self.assertEqual(int(path.used.sum()), 8)

    def test_clean_update_reconstructs_h203_from_nonempty_state(self):
        path = c.live.LivePathway()
        blank = np.zeros((7,7), np.int16)
        glyph = blank.copy()
        glyph[3,3] = 100
        fields = c.patterns(blank, glyph)
        path.model.step(fields, 0)
        path.spikes[0] = 7
        path.last = blank
        counts = path.spikes.copy()
        other = deepcopy(path)
        examples = {"a":fields, **{key:[] for key in c.base.FOCUS}}
        for view, sent in ((glyph,[]), (blank,["d"]), (glyph,["a"]), (glyph,["a"])):
            obs = path.sample(view, sent)
            c.intervention(other, obs["active"], sent, replace=obs["active"])
            self.assertEqual(c.snapshot(path, examples, counts), c.snapshot(other, examples, counts))
        snap = c.snapshot(path, examples, counts)
        self.assertEqual(snap["new_spikes"][0], 1)
        self.assertEqual(snap["spikes"][0], 8)


if __name__ == "__main__":
    unittest.main()
