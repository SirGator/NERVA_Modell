from pathlib import Path
import tempfile
import unittest

from PIL import Image

from . import delayed, journal, rate_audit as audit


def row(key="a", image="one", previous=()):
    keys = [key] if key else []
    return dict(image=image, sent=keys, executed=list(previous), keys=keys, motor=[5, 5])


class RateAuditTests(unittest.TestCase):
    def test_prefix_includes_first_different_action_but_not_its_feedback(self):
        base = [row(), row(previous="a"), row(previous="a")]
        live = [row(), row("d", previous="a"), row(previous="d")]
        offline = [row(), row("d"), row("d")]
        result = audit.compare(base, live, offline)
        self.assertEqual(result["first_difference"], dict(image=None, executed=3, motor=None, sent=2))
        self.assertEqual(result["shared_input_windows"], 2)
        self.assertIs(result["corrected_replay_matches"], True)
        for key in ("motor", "keys"):
            broken = [row(), dict(offline[1], **{key: []}), row()]
            with self.assertRaisesRegex(ValueError, "window 2"):
                audit.compare(base, live, broken)

    def test_different_handover_and_complete_history(self):
        result = audit.compare([row()], [row(image="other")], [row("d")])
        self.assertEqual(result["shared_input_windows"], 0)
        self.assertIsNone(result["corrected_replay_matches"])
        self.assertEqual(result["first_difference"]["image"], 1)
        self.assertEqual(audit.compare([row()], [row()], [row()])["shared_input_windows"], 1)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            audit.compare([row()], [row()], [])

    def test_last_epoch_counts_taps_and_ties_separately(self):
        rows = [row("")]*540 + [row("a")]*80 + [row("d")]*10 + [row("")]*90
        blocks = audit.blocks(rows)
        self.assertEqual(blocks[-1], dict(active=90, a=80, d=10, tied_max=180, silent=0))
        self.assertTrue(delayed.sustained(blocks[0], blocks[-1]))
        self.assertFalse(delayed.sustained(blocks[-1], blocks[-1]))
        with self.assertRaises(ValueError):
            audit.blocks(rows[:-1])

    def test_rgb_handover_and_changed_frame(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder/"frames").mkdir()
            ppm = folder/"one.ppm"
            im = Image.new("RGB", (4, 3))
            im.save(ppm)
            key = journal.save_frame(folder, ppm)
            stored = audit.frame(folder, key)
            im.putpixel((1, 0), (1, 0, 0))
            im.putpixel((3, 1), (0, 1, 1))
            self.assertEqual(audit.pixels(stored, im),
                             dict(size=(4, 3), changed=2, bbox=(1, 0, 4, 2)))
            im.save(folder/"frames"/(key+".png"))
            with self.assertRaisesRegex(ValueError, "changed"):
                audit.frame(folder, key)

    def test_control_hash_and_copy_are_checked_independently(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            path = folder/"61-corrected.json.gz"
            run = dict(settings=dict(audit.CONFIG, verify=False), rate_correction=True,
                       reference=False, sha256="stale")
            journal.store(path, [dict(prefix=[], n=0, pending=["a"])])
            with self.assertRaisesRegex(ValueError, "replay file"):
                audit.control(folder, run, 61, "corrected", [])
            run["sha256"] = journal.fingerprint(path)
            with self.assertRaisesRegex(ValueError, "pending copy"):
                audit.control(folder, run, 61, "corrected", [])
