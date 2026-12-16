"""Exercise rotation, publication and interruption with owned scratch files only."""

import fcntl
import gzip
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from baby0.vm import FUNCTIONS
from ndm_desktop.model import digest

from . import archive, watch


def write(path, value):
    data = value if isinstance(value, bytes) else json.dumps(value).encode()
    path.write_bytes(data)
    return digest(data)


def fixture(root):
    live, copied = root / "live", root / "references"
    slot = live / "b"
    for folder in (live, slot, copied):
        folder.mkdir(mode=0o700)
    binary = write(root / "ndm1", b"stand-in executable bytes")
    manifest = write(
        live / "manifest.json",
        {"arm": "joint", "functions": FUNCTIONS, "environment": {"binary": binary}},
    )
    vm = write(slot / "vm.bin", b"stand-in VM bytes")
    model = write(slot / "model.ndm", b"stand-in model bytes")
    image = digest(b"frame")
    frame = write(slot / "screen.rgb.gz", gzip.compress(b"frame"))
    zero = {"blocked": 0, "changed": 0, "changes": 0, "growth": 0, "spikes": 0}
    lines = [
        {"kind": "start", "rgb": image, "us": 0, "step": 0},
        dict(
            kind="live",
            step=1,
            us=1,
            rgb=image,
            after=image,
            start_us=0,
            applied_us=1,
            captured_us=1,
            event={},
            reads=2,
            xy=[640, 400],
            clipped=False,
            seen=0,
            applied="wait",
            new=None,
            result=dict(mode="joint", step=1, action="wait", **zero),
            **zero,
        ),
        {
            "kind": "checkpoint",
            "step": 1,
            "us": 2,
            "model": model,
            "guest": vm,
            "after": image,
        },
    ]
    prefix = b"".join(json.dumps(row).encode() + b"\n" for row in lines)
    write(live / "journal.jsonl", prefix + b"not committed")
    state = dict(
        step=1,
        slot="b",
        manifest=manifest,
        journal=digest(prefix),
        offset=len(prefix),
        files={"vm.bin": vm, "model.ndm": model, "screen.rgb.gz": frame},
        xy=[640, 400],
        interventions=0,
        actions={"wait": 1},
        after=image,
        uses={},
        seen=0,
        **zero,
    )
    write(live / "current.json", state)
    write(slot / "pair.json", state)
    return live, copied


class Reference(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.live, self.out = fixture(Path(tmp.name))

    def test_existing_readers_survive_rotation(self):
        copy = archive.copy_file

        def replaced(*args, **kwargs):
            if (self.live / "b").exists():
                (self.live / "b").rename(self.live / "retired")
                (self.live / "current.json").replace(self.live / "old.json")
                write(self.live / "current.json", {"step": 2})
            return copy(*args, **kwargs)

        with patch.object(archive, "copy_file", replaced):
            result = archive.capture(self.live, self.out, 1)
        self.assertEqual(result["uncommitted_bytes"], 0)
        self.assertEqual((self.out / "1/b/vm.bin").read_bytes(), b"stand-in VM bytes")
        with self.assertRaises(ValueError):
            archive.capture(self.live, self.out, 1)

    def test_reject_bad_model_or_wrong_clock(self):
        with self.assertRaises(ValueError):
            archive.capture(self.live, self.out, 2)
        write(self.live / "b/model.ndm", b"unrelated generation")
        with self.assertRaises(ValueError):
            archive.capture(self.live, self.out, 1)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_no_live_writes(self):
        with self.assertRaises(ValueError):
            archive.capture(self.live, self.live / "unsafe", 1)
        self.assertFalse((self.live / "unsafe").exists())
        target = self.live / "b/model.ndm"
        target.rename(target.with_name("elsewhere"))
        target.symlink_to("elsewhere")
        with self.assertRaises(OSError):
            archive.capture(self.live, self.out, 1)

    def monitor_fixture(self):
        (self.out / "36000").mkdir()
        pair = archive.packet(self.live / "current.json")
        pair["step"] = 36000
        write(self.out / "36000/current.json", pair)
        write(self.live / "current.json", pair)
        write(self.live / "session.json", {"nonce": "x", "running": True})
        lock = (self.live / "run.lock").open("xb")
        self.addCleanup(lock.close)
        return pair, lock

    def test_no_writer_stops_watcher(self):
        self.monitor_fixture()
        watch.watch(self.live, self.out, delay=0)
        self.assertEqual(
            archive.packet(self.out / "watch.json")["phase"], "interrupted"
        )

    def test_session_change_stops_watcher(self):
        _, lock = self.monitor_fixture()
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.assertEqual(watch.owner(self.live), os.getpid())

        def change_session(_):
            write(self.live / "session.json", {"nonce": "new", "running": True})

        with patch.object(watch.time, "sleep", change_session):
            watch.watch(self.live, self.out, delay=0)
        self.assertEqual(
            archive.packet(self.out / "watch.json")["phase"], "interrupted"
        )

    def test_final_marker_even_after_writer_exit(self):
        pair, _ = self.monitor_fixture()
        pair["step"] = watch.END
        write(self.live / "current.json", pair)
        write(self.live / "session.json", {"nonce": "x", "running": False})
        with patch.object(
            watch, "capture", return_value={"steps": watch.END}
        ) as capture:
            watch.watch(self.live, self.out, delay=0)
            capture.assert_called_once_with(self.live, self.out, watch.END)
        self.assertEqual(archive.packet(self.out / "watch.json")["phase"], "archived")


if __name__ == "__main__":
    unittest.main()
