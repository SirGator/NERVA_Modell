"""Synthetic message strips, independent of OCR, guest and model."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from . import journal, reply_pixels as rp


def screen(*messages):
    """Lowercase is a green message, uppercase a purple one, '?' an empty reply."""
    rgb = np.full((800, 1280, 3), 255, np.uint8)
    for i, marker in enumerate(messages):
        y = 208+65*i
        reply = not marker.islower()
        rgb[y:y+55, 36:852] = (241, 236, 248) if reply else (230, 245, 244)
        rgb[y+16:y+30, 52:90] = (98, 66, 141) if reply else (0, 111, 120)
        if marker != "?":
            x = 178+ord(marker)
            rgb[y+16:y+30, x:x+40] = (16, 43, 60)
    # Draft and status text must never count as a reply.
    rgb[700:740, 180:400] = (16, 43, 60)
    return rgb


def inspect(screens, cutoff=96):
    rows = [dict(image=key, sent=["a"]) for key in [""]*3+screens]
    with patch.object(rp.rate_audit, "frame", side_effect=lambda _, key: screen(*key)):
        return rp.detect(Path("."), rows, 4, cutoff)


class ReplyPixelTests(unittest.TestCase):
    def test_guest_then_text_below_prior_reply(self):
        n, status, guest, ink = inspect(["aB", "aBc", "aBc?", "aBcD"])
        self.assertEqual((n, status, guest, ink), (7, "guest_then_reply", 5, 560))
        self.assertEqual(inspect(["aB", "aBc", "aBc?"])[1], "uncertain_pixels")
        self.assertIsNone(inspect(["aB", "aBc", "aBdF"])[0])
        self.assertIsNone(inspect(["aB", "aB", "aB"])[0])

    def test_skipped_guest_view_needs_matching_scroll_history(self):
        self.assertEqual(inspect(["aBcD", "cDeF"])[:2], (5, "pair_in_one_frame"))
        self.assertEqual(inspect(["aBcD", "xYeF"])[:2], (None, "uncertain_history"))
        self.assertEqual(inspect(["", "aB"])[:2], (5, "pair_in_one_frame"))

    def test_next_submission_and_both_cutoffs(self):
        self.assertEqual(inspect(["", "a", "a", "a", "a", "aB"])[:2], (None, "next_submission"))
        self.assertEqual(inspect(["", "a", "aB"], 5)[:2], (None, "cutoff"))
        for n in (48, 96):
            self.assertIsNone(rp.first_display(".", [{}]*(n+1), n, n))

    def test_ack_is_separate_from_first_visible_pixels_and_mixed_end(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            images = [""]*4+["a", "aB", "aB", "aB", "aBc", "aBcD"]
            rows = [dict(i=i, t=1000*i, sent=["a"], image=key) for i, key in enumerate(images)]
            log = [dict(type="request", id=1, text="aaaa"), dict(type="shown", id=1, t=3500),
                   dict(type="request", id=2, text="aaaa"), dict(type="shown", id=2, t=7500)]
            for name, entries in [("journal", rows), ("dialogue", log)]:
                (folder/(name+".jsonl")).write_text("".join(journal.compact(r)+"\n" for r in entries))
            journal.store(folder/"meta.json", dict(completed=True, observations=10, steps=10, apps=["continue"],
                          social=dict(auto_send=4, arm="mixed", midpoint=8),
                          journal_sha256=journal.fingerprint(folder/"journal.jsonl"),
                          dialogue_sha256=journal.fingerprint(folder/"dialogue.jsonl")))
            with patch.object(rp.rate_audit, "frame", side_effect=lambda _, key: screen(*key)):
                result = rp.audit(folder)
                self.assertEqual(rp.first_display(folder, rows, 4, 8), 6)
                self.assertEqual(rp.audit(folder, [2])["turns"], result["turns"][1:])
            first, last = result["turns"]
            self.assertEqual((first["journal_index"], first["frame_t"], first["shown_t"]), (5, 5000, 3500))
            self.assertEqual(result["matched"], 1)
            self.assertIsNone(last["journal_index"])
            self.assertEqual(last["status"], "cutoff")
