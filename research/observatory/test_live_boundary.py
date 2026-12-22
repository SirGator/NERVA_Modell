"""Preserve the complete native checkpoint if QEMU stalls during its save."""

from contextlib import ExitStack
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import journal, live


class LiveBoundaryTests(unittest.TestCase):
    def test_native_model_is_saved_before_guest_snapshot_request(self):
        with TemporaryDirectory() as work, ExitStack() as observer:
            folder = Path(work)
            model = folder / "model.nvm"
            log = folder / "journal.jsonl"
            log.write_text('{"i":0}\n')
            observer.callback(model.write_bytes, b"saved on observer EOF")
            stream = object()
            meta = {"snapshot": "run123"}

            def fail_snapshot(connection, save, name):
                self.assertEqual((connection, save, name), (stream, True, "run123"))
                pending = json.loads((folder / "meta.json").read_text())
                self.assertTrue(pending["guest_snapshot_pending"])
                self.assertNotIn("completed", pending)
                self.assertEqual(pending["observations"], 1)
                self.assertEqual(pending["journal_sha256"], journal.fingerprint(log))
                self.assertEqual(pending["native"], {
                    "sha256": journal.fingerprint(model), "offset": 101,
                    "last_sent": ["kp_2"], "last_blocked_motion": "kp_2",
                })
                raise TimeoutError("guest still saving")

            with (patch.object(live, "snapshot", side_effect=fail_snapshot),
                  self.assertRaises(TimeoutError)):
                live.save_independent_snapshot(
                    stream, observer, folder, meta, model, 100, 1, ["kp_2"], "kp_2",
                )

            self.assertTrue(json.loads((folder / "meta.json").read_text())["guest_snapshot_pending"])


if __name__ == "__main__":
    unittest.main()
