import io
import json
import struct
import unittest
from unittest.mock import Mock, patch

import numpy as np

from . import live_contacts as live


def checkpoint(tick, magic, field=None):
    head = json.dumps(dict(tick=tick, reentry=field)).encode()
    path = Mock()
    path.open.return_value = io.BytesIO(struct.pack("<8sI", magic, len(head))+head)
    return path


class LiveTest(unittest.TestCase):
    def test_pre_update_drive_and_two_different_weight_one_states(self):
        model = live.LiveContacts()
        a = list(range(136))
        first = live.observe(model, a, 0)
        self.assertIs(first["confirmed"], False)
        self.assertEqual(first["drive"][0], 136-16*136-128)
        self.assertEqual(first["formed"], 136)
        second = live.observe(model, a, 0)
        self.assertIs(second["confirmed"], False)
        self.assertEqual(second["drive"][0], 8)
        self.assertEqual(second["fired"], [0])
        self.assertEqual((second["up"], second["formed"]), (136,0))
        third = live.observe(model, [200], 0)
        self.assertIs(third["confirmed"], True)
        self.assertEqual((third["up"], third["down"]), (1,136))
        self.assertEqual((third["formed"], third["removed"], third["contacts"]), (0,0,136))
        self.assertEqual(model.w[0,[1,200]].tolist(), [1,1])
        self.assertEqual(model.on[0,[1,200]].tolist(), [True,False])
        fourth = live.observe(model, [202], 0)
        self.assertIs(fourth["confirmed"], False)
        self.assertEqual((fourth["formed"], fourth["removed"], fourth["contacts"]), (1,136,1))
        self.assertEqual(fourth["down"], 137)

    def test_frozen_keys_and_no_copy_leave_masks_unchanged(self):
        model = live.LiveContacts()
        a = list(range(8))
        for key in (0,1,1):
            live.observe(model, a, key)
        weights, mask, copies = model.w.copy(), model.on.copy(), model.copies.copy()
        for key, learn, fired in ((0,False,[1]), (None,True,[0,1]), (1,False,[0])):
            result = live.observe(model, a, key, learn)
            self.assertIsNone(result["confirmed"])
            self.assertEqual(result["fired"], fired)
            self.assertEqual(sum(result[field] for field in ("up","down","formed","removed")), 0)
        np.testing.assert_array_equal(weights, model.w)
        np.testing.assert_array_equal(mask, model.on)
        self.assertEqual(copies, model.copies)
        self.assertIs(live.observe(model, [200], 0)["confirmed"], False)

    def test_original_and_baseline_have_same_weights_and_different_probes(self):
        paths = live.LivePathway(baseline=True), live.LivePathway()
        blank = np.zeros((7,7), np.int16)
        glyph = blank.copy()
        glyph[3,3] = 100
        screen = np.full_like(blank, 100)
        for path in paths:
            path.sample(blank, ["r"])
            for _ in range(2):
                active = path.sample(glyph, ["a"])["active"]
                path.sample(blank, [])
        left, right = paths
        changed = left.sample(screen, ["a"])
        right.sample(blank, ["a"])
        self.assertTrue(changed["confirmed"])
        self.assertGreater(changed["up"], 0)
        self.assertEqual(changed["formed"], 0)
        examples = {"a":active, **{letter:[] for letter in live.base.FOCUS}}
        result = live.endpoint(left, right, examples, "sample")
        self.assertEqual(result["original"]["weights"], result["baseline"]["weights"])
        self.assertEqual(result["original"]["copies"], {"a":3,"r":1})
        self.assertEqual(result["original"]["correct"], ["a"])
        self.assertEqual(result["alternative"]["correct"], ["a"])
        self.assertEqual(result["baseline"]["correct"], [])
        self.assertEqual(result["baseline_comparison"]["gained"], ["a"])
        self.assertEqual(result["changed_mask"], 0)
        self.assertEqual(result["changed"], changed["up"])
        self.assertEqual(left.events[1]["used"], 0)
        self.assertEqual(left.events[3]["used"], len(active))
        self.assertEqual(result["original"]["used_still_conducting"], len(active))
        self.assertEqual(left.events[-1]["mask"], result["original"]["mask"])

    def test_checkpoint_retains_mask_at_one_and_verifies_header(self):
        start = live.base.local_build.START
        model, grid, counts = live.history(checkpoint(start,b"NV120S01"), start)
        self.assertFalse(model.on.any())
        self.assertIsNone(grid)
        self.assertEqual(sum(counts), 0)
        tick = start+68*32
        model.w[0,:3] = [1,1,2]
        model.on[0,:3] = [False,True,True]
        cells = [dict(id=1_012_346+i, params=dict(membrane_tau_us=20000), threshold=1,
                      last_update=(tick-31)*10000, spike_count=i) for i in range(live.K)]
        field = dict(weights=model.w.tolist(), on=model.on.tolist(), last=[1]*(800*1280), cells=cells)
        saved, grid, spikes = live.history(checkpoint(tick,b"NV203P01",field), tick)
        np.testing.assert_array_equal(saved.w, model.w)
        np.testing.assert_array_equal(saved.on, model.on)
        self.assertEqual(grid.shape, (800,1280))
        self.assertEqual(spikes, list(range(live.K)))
        with self.assertRaises(ValueError):
            live.history(checkpoint(tick,b"NV120S01",field), tick)
        field["on"][0][2] = False
        with self.assertRaises(ValueError):
            live.history(checkpoint(tick,b"NV203P01",field), tick)
        field["on"] = model.on.astype(int).tolist()
        with self.assertRaises(ValueError):
            live.history(checkpoint(tick,b"NV203P01",field), tick)

    def test_slot_16_exchange_keeps_last_pending_copy(self):
        blank = np.zeros((7,7), np.int16)
        shown = blank.copy()
        shown[3,3] = 100
        for arm in ("view","reset"):
            source, actual, alternative = live.LivePathway(), live.LivePathway(baseline=True), live.LivePathway()
            timeline, block = [], []
            previous = ["r"]
            for slot in range(17):
                image = "a" if arm == "view" and slot == 16 else "blank"
                frame = shown if image == "a" else blank
                result = source.sample(frame, previous)
                ticks = [dict(copy=[s == 0 and previous == [p] for p in live.k.PORTS],
                              relay=[int(1 <= s <= 8 and i in result["fired"]) for i in range(live.K)])
                         for s in range(32)]
                sent = ["a"] if slot == 15 else []
                role = "observe" if slot < 6 else "own" if slot < 16 else "feedback"
                block.append(dict(i=slot, arm=arm, trial=0, episode=0, slot=slot, task=8, role=role,
                                  external=live.base.demonstration(0,slot) if slot < 6 else [],
                                  executed=previous, sent=sent, image=image, sensor=image,
                                  after="a" if slot == 15 else image,
                                  net=dict(keys=sent, local=dict(result,coupled=True), bins=ticks)))
                previous = sent
            with patch.object(live.damped, "raster", side_effect=lambda _,r:shown if r["image"]=="a" else blank), \
                    patch.object(live.damped, "after_grid", return_value=shown):
                boundary = live.damped.lesson(None, arm, 0, block, actual, alternative, ["r"], {}, timeline)
            self.assertEqual(boundary["copy"], ["a"])
            self.assertEqual(boundary["changed_pixels"], 1)
            self.assertEqual(timeline[-1]["copy"], ["a"])
            self.assertIs(timeline[-1]["confirmed"], False)
            self.assertEqual(actual.model.copies, ["r","a"])
            self.assertEqual(actual.model.copies, alternative.model.copies)
            self.assertEqual(bool(actual.model.on.any()), arm == "view")
            self.assertEqual(bool(alternative.model.on.any()), arm == "reset")


if __name__ == "__main__":
    unittest.main()
