"""Check multi-block coordination without opening a guest."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import continuous, journal


class ContinuousTests(unittest.TestCase):
    def test_blocks_follow_the_last_verified_checkpoint(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source, output = root / "source", root / "session"
            source.mkdir()

            def save(folder, offset, **details):
                journal.store(folder / "meta.json", {"native": {"offset": offset},
                                                      "mode": "desktop-peak", **details})

            save(source, 512)
            parents = []

            def execute(command, *, stdout, stderr, check):
                child = Path(command[5])
                parent = Path(command[command.index("--resume") + 1])
                parents.append(parent)
                child.mkdir()
                save(child, 512 + 120 * len(parents), observations=120, parent=str(parent),
                     parent_hash=journal.fingerprint(parent / "meta.json"))

            def status(folder):
                return json.loads((folder / "meta.json").read_text())

            with patch.object(continuous, "checkpoint", side_effect=status), \
                    patch.object(continuous.subprocess, "run", side_effect=execute):
                continuous.extend(root / "guest", source, output, blocks=2, windows=120, delay=0.4)
                self.assertEqual(parents, [source, output / "block-01"])
                with self.assertRaises(FileExistsError):
                    continuous.extend(root / "guest", source, output, blocks=2, windows=120, delay=0.4)

    def test_refuses_to_continue_after_a_child_with_the_wrong_clock(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source, output = root / "source", root / "session"
            source.mkdir()
            journal.store(source / "meta.json", {})
            parent = {"native": {"offset": 512}, "mode": "desktop-peak"}
            child = {"native": {"offset": 633}, "observations": 120, "parent": str(source),
                     "parent_hash": journal.fingerprint(source / "meta.json")}
            with patch.object(continuous, "checkpoint", side_effect=[parent, child]), \
                    patch.object(continuous.subprocess, "run") as process:
                with self.assertRaisesRegex(ValueError, "expected continuation"):
                    continuous.extend(root / "guest", source, output, blocks=2, windows=120, delay=0.4)
                self.assertEqual(process.call_count, 1)
