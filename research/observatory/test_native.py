"""Check the continuation boundary without touching any guest."""
import argparse
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from . import journal, live


class NativeTests(unittest.TestCase):
    def test_parent_task_cannot_be_substituted(self):
        old = dict(document={"name":"Aufgabe.txt"})
        for task, apps in [("Task", None), (None, ["thunar"])]:
            with self.assertRaises(ValueError):
                live.schedule(argparse.Namespace(task=task, apps=apps), old)
        self.assertEqual(live.schedule(argparse.Namespace(task=None, apps=None), old),
                         (None, ["continue"]))

    def test_reject_mismatched_feedback_offset_and_digest(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            state = folder / "model.nvm"
            state.write_bytes(b"private")
            (folder/"journal.jsonl").write_text('{"i":0,"end":850000,"sent":["a"]}\n')
            m = dict(binary=journal.fingerprint(state), observations=1, native=dict(sha256=journal.fingerprint(state),
                                                             offset=17, last_sent=["a"]))
            head = dict(offset=17, structure_at=17, keys=["a", "d"])
            self.assertEqual(journal.native_feedback(m, head), ["a"])
            real = journal.fingerprint
            with patch.object(journal, "fingerprint", side_effect=lambda file=None: real(file) if file else m["binary"]):
                self.assertEqual(journal.native_input(folder, m), state)
                with self.assertRaises(ValueError):
                    journal.native_input(folder, m | {"native":m["native"] | {"last_sent":["d"]}})
                state.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    journal.native_input(folder, m)
            for changed in [dict(offset=16), dict(structure_at=18), dict(keys=["d"])]:
                with self.assertRaises(ValueError):
                    journal.native_feedback(m, head | changed)

    @unittest.skipUnless(journal.BINARY.exists(), "build --release --example observe")
    def test_no_partial_on_cancel_and_restart_at_last_action(self):
        settings = dict(seed=51,cells=32,resolution=8,rgb=False,coding="poisson",
                        keyboard="ad",plastic=True,feedback=True,fanout=4,
                        architecture="cortical",distributed=True,motor_scale=.1,verify=True)
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            frame = folder / "frame.ppm"
            frame.write_bytes(b"P6\n8 8\n255\n"+bytes([148,100,99])*64)
            mid = folder / "checkpoint.nvm"
            with self.assertRaisesRegex(RuntimeError, "cancel"):
                with journal.process(settings, save_model=mid) as (_, query, _):
                    query(dict(frame=str(frame), feedback=[]))
                    raise RuntimeError("cancel")
            self.assertFalse(mid.exists())
            def run(n, save, previous, load=None):
                with journal.process(settings, load_model=load, save_model=save) as (h,q,_):
                    self.assertEqual(h.get("offset",0), 7 if load else 0)
                    for i in range(n):
                        row = q(dict(frame=str(frame), feedback=previous))
                        self.assertTrue(row["identical"])
                        previous = row["keys"]
                    return previous
            run(21, folder/"reference.nvm", [])
            last = run(7, mid, [])
            run(14, folder/"resumed.nvm", last, mid)
            self.assertEqual((folder/"reference.nvm").read_bytes(),
                             (folder/"resumed.nvm").read_bytes())
