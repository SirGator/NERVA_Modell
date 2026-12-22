from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import journal, recover_checkpoint


class RecoveryTests(unittest.TestCase):
    def test_requires_named_paused_snapshot_and_preserves_original_journal(self):
        with TemporaryDirectory() as work:
            guest, parent, branch, replay, output = [
                Path(work) / name for name in ("guest", "parent", "branch", "replay", "output")
            ]
            for folder in (guest, parent, branch, replay):
                folder.mkdir()
            (guest / "iso.sha256").write_text("iso\n")
            (parent / "journal.jsonl").write_text('{"i":0}\n')
            journal.store(parent / "meta.json", dict(
                completed=1, observations=1, steps=1, apps=["continue"],
                journal_sha256=journal.fingerprint(parent / "journal.jsonl"),
                native=dict(offset=400), pointer=[5, 6],
            ))
            parent_hash = journal.fingerprint(parent / "meta.json")
            meta = dict(parent=str(parent), parent_hash=parent_hash, iso="iso",
                        snapshot="run123", binary="observer", steps=1,
                        apps=["continue"], protocol="independent-desktop")
            journal.store(branch / "meta.json", meta)
            row = journal.compact(dict(i=0, sent=["kp_6"]))
            (branch / "journal.jsonl").write_text(row + "\n")
            (branch / "actions.jsonl").write_text(
                '{"origin":"neuronal","type":"abs","values":[7,6]}\n'
            )
            model = replay / "model.nvm"
            model.write_bytes(b"reconstructed model")
            journal.store(replay / "report.json", dict(
                source=str(parent), source_hash=parent_hash, branch=str(branch),
                verified_windows=1, binary="observer", offset=401, last_sent=["kp_6"],
                last_blocked_motion=None, prefix_sha256=sha256((row + "\n").encode()).hexdigest(),
                model=journal.fingerprint(model),
            ))
            with patch.object(recover_checkpoint, "session"), \
                    patch.object(recover_checkpoint, "request") as request, \
                    patch.object(recover_checkpoint.audit_task, "audit", return_value={"windows": 1}):
                request.side_effect = [{"status": "paused"}, "--      other 2 GiB"]
                with self.assertRaisesRegex(ValueError, "expected snapshot"):
                    recover_checkpoint.recover(guest, branch, replay, output)
                self.assertFalse(output.exists())
                request.side_effect = [{"status": "paused"}, "--      run123 2 GiB"]
                self.assertEqual(recover_checkpoint.recover(guest, branch, replay, output), {"windows": 1})
            recovered = journal.validated(output)
            self.assertEqual(recovered["pointer"], [7, 6])
            self.assertEqual(recovered["native"]["offset"], 401)
            self.assertEqual((output / "model.nvm").read_bytes(), model.read_bytes())
            with self.assertRaises(ValueError):
                journal.validated(branch)

            pending = meta | dict(guest_snapshot_pending=True, observations=1,
                                  journal_sha256=journal.fingerprint(branch / "journal.jsonl"),
                                  native=recovered["native"])
            journal.store(branch / "meta.json", pending)
            (branch / "model.nvm").write_bytes(model.read_bytes())
            with patch.object(recover_checkpoint, "session"), \
                    patch.object(recover_checkpoint, "request",
                                 side_effect=[{"status": "paused"}, "--      run123 2 GiB"]), \
                    patch.object(recover_checkpoint.audit_task, "audit", return_value={"windows": 1}):
                direct = output.with_name("direct")
                recover_checkpoint.recover(guest, branch, branch, direct)
            self.assertNotIn("guest_snapshot_pending", journal.validated(direct))
            with self.assertRaises(ValueError):
                journal.validated(branch)
