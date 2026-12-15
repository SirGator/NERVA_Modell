"""Protocol and retention tests using real NDM-0 processes."""

import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm0.host import BIN

from .study import PROBE, allowed, wiring


def invoke(args, requests, success=True):
    request = "".join(json.dumps(item) + "\n" for item in requests)
    result = subprocess.run(
        [BIN, *args], input=request, capture_output=True, check=False, text=True, timeout=30
    )
    if success:
        result.check_returncode()
    elif result.returncode == 0:
        raise AssertionError("protocol violation accepted")
    return [json.loads(row) for row in result.stdout.splitlines()]


class Stream(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.args = ["--stream", "85000", "8500"]
        self.state = self.root / "state"
        self.save = {"save": str(self.state)}
        self.images = []
        for i in range(2):
            f = self.root / f"{i}.rgb"
            f.write_bytes(bytes([255 * i]) * 768)
            self.images.append({"path": str(f), "width": 16, "height": 16})

    def test_idle_tail_and_growth_survive_restart(self):
        before = self.images * 11
        after = self.images * 3
        whole = invoke(self.args, before + after)
        interrupted = invoke(self.args, [*before, self.save])
        self.assertEqual(interrupted[:-1], whole[: len(before)])
        self.assertEqual(interrupted[-1], {"saved": True})
        self.assertEqual(invoke(["--resume", self.state], after), whole[len(before) :])
        frozen = invoke([*self.args, "frozen"], self.images * 2)
        self.assertTrue(all(x["changes"] == x["limited"] == x["growth"] == 0 for x in frozen))

    def test_bad_checkpoint_and_non_overwrite(self):
        invoke(self.args, [self.save])
        data = self.state.read_bytes()
        invoke(self.args, [self.save], success=False)
        self.assertEqual(data, self.state.read_bytes())
        for corrupt in (data[:-1], data + b"x", b"bad"):
            self.state.write_bytes(corrupt)
            invoke(["--resume", self.state], [], False)
            self.assertNotEqual(
                subprocess.run([PROBE], input=corrupt, capture_output=True, check=False).returncode, 0
            )

    def test_frame_shape(self):
        for shape in ((0, 16), (8192, 8192), (16, 17), (12, 16)):
            invoke(self.args, [dict(self.images[0], width=shape[0], height=shape[1])], False)
        invoke(self.args, [*self.images, dict(self.images[0], width=32, height=8)], False)
        invoke(self.args, [dict(self.images[0], action="left")], False)
        seq = invoke(self.args, [self.images[1], self.images[1], self.images[0]])
        self.assertEqual([a["pixels"] for a in seq], [256, 0, 256])

    def test_opening_boundary(self):
        self.assertFalse(allowed("open", 300, True))
        self.assertTrue(allowed("open", 301, True))
        self.assertTrue(allowed("replace", 300, False))
        self.assertFalse(allowed("replace", 301, False))
        self.assertFalse(allowed("blocked", 599, True))
        sites, late = wiring(8541)
        self.assertEqual(len(set().union(*sites)), 112)
        self.assertEqual(len(set(late)), 2)
