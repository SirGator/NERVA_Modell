"""Test paired lineage from a carried model through repeated desktop saves."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import journal, paired_exploration


class SourceTests(unittest.TestCase):
    def test_follow_multiple_blocks_and_reject_a_changed_predecessor(self):
        with TemporaryDirectory() as work:
            root, first, second = [Path(work) / name for name in ("root", "first", "second")]
            for folder in (root, first, second):
                folder.mkdir()
                (folder / "journal.jsonl").write_text('{"i":0,"image":"start"}\n')

            def save(folder, offset, **details):
                journal.store(folder / "meta.json", dict(
                    completed=True, observations=1, steps=1, apps=["continue"],
                    journal_sha256=journal.fingerprint(folder / "journal.jsonl"),
                    native=dict(offset=offset), **details,
                ))

            save(root, 100, new_environment=True, carried_model="checkpoint")
            save(first, 101, parent=str(root), parent_hash=journal.fingerprint(root / "meta.json"))
            save(second, 102, parent=str(first), parent_hash=journal.fingerprint(first / "meta.json"))
            _, origin, earlier = paired_exploration.source(second)
            self.assertEqual(origin, ("checkpoint", "start", 100))
            self.assertEqual(earlier, [first])

            save(first, 101, parent=str(root), parent_hash=journal.fingerprint(root / "meta.json"),
                 motor_homeostasis_learning=True)
            with self.assertRaisesRegex(ValueError, "ancestry"):
                paired_exploration.source(second)
