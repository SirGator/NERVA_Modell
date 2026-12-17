"""Black-box checks for acknowledged Baby-1 RGB streaming and checkpoints."""

import json
import subprocess
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
BIN = LAB / "target/release/examples/baby1_copy"
LEGACY = LAB / "target/release/examples/baby1_native"
MOTORS = ("left", "right", "up", "down", "click", "a", "b")
COPY_BASE = 1539


@contextmanager
def process(*args, binary=BIN):
    with subprocess.Popen(
        [binary, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as child:

        def request(**fields):
            child.stdin.write(json.dumps(fields) + "\n")
            child.stdin.flush()
            line = child.stdout.readline()
            if not line:
                raise RuntimeError(f"Native host exited before answering {fields}")
            return json.loads(line)

        yield request
        child.stdin.close()
        if child.wait(timeout=30):
            raise RuntimeError("Native host exited with an error")


def start(policy, mode="random"):
    return process("--stream", "90601", "test", mode, "--action-copy", policy)


class CopyStreamTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.frames = []
        for phase in range(3):
            values = bytes(
                ((x * 87 + y * 43 + c * 71 + phase * 101) % 256)
                for y in range(12)
                for x in range(18)
                for c in range(3)
            )
            p = self.root / f"{phase}.rgb"
            p.write_bytes(values)
            self.frames.append({"width": 18, "height": 12, "path": str(p)})

    def nonwait(self, request):
        for _ in range(16):
            action = request(**self.frames[0])
            self.assertEqual(action["copy"]["spikes"], [])
            if action["action"] != "wait":
                return action
        self.fail("no emitted command to acknowledge")

    def confirm(self, request, step, action):
        self.assertEqual(
            request(ack={"step": step, "action": action}), {"acknowledged": True}
        )

    def test_matched_graph_copy_arrivals_and_real_rgb_path(self):
        topology = {}
        for policy, onset in (("off", None), ("immediate", 250), ("delayed", 10250)):
            with start(policy) as request:
                first = self.nonwait(request)
                topology[policy] = tuple(
                    first[key] for key in ("cells", "edges", "topology")
                )
                self.assertGreater(first["copy"]["effect_spikes"], 0)
                self.assertGreater(first["copy"]["feedback_arrivals"], 0)
                action, step = first["action"], first["step"]
                self.assertFalse(
                    request(ack={"step": step + 1, "action": action})["acknowledged"]
                )
                self.assertFalse(
                    request(ack={"step": step, "action": "wait"})["acknowledged"]
                )
                self.confirm(request, step, action)
                self.assertFalse(
                    request(ack={"step": step, "action": action})["acknowledged"]
                )
                reply = request(**self.frames[1])
                self.assertEqual(reply["copy"]["ack_step"], step)
                self.assertEqual(reply["copy"]["action"], action)
                self.assertEqual(reply["copy"]["scheduled_us"], onset)
                first_copy = COPY_BASE + 4 * MOTORS.index(action)
                expected = (
                    [[onset, i] for i in range(first_copy, first_copy + 4)]
                    if onset is not None
                    else []
                )
                self.assertEqual(reply["copy"]["spikes"], expected)
                self.assertGreater(reply["copy"]["effect_spikes"], 0)
                self.assertGreater(reply["copy"]["feedback_arrivals"], 0)
                self.assertEqual(reply["copy"]["changes"], 0)
                self.assertFalse(
                    request(ack={"step": step, "action": action})["acknowledged"]
                )
                self.assertEqual(request(**self.frames[2])["copy"]["spikes"], [])
        self.assertEqual(len(set(topology.values())), 1)

    def test_no_direct_return_without_native_effect_spikes(self):
        blank = self.root / "blank.rgb"
        blank.write_bytes(bytes([96, 96, 96]) * (18 * 12))
        stimulus = {"width": 18, "height": 12, "path": str(blank)}
        with process("--stream", "90601", "test", "random", binary=LEGACY) as request:
            baseline = request(**stimulus)
        with start("immediate") as request:
            expanded = request(**stimulus)
            copy = expanded.pop("copy")
            self.assertEqual(copy["spikes"], [])
            self.assertEqual(copy["effect_spikes"], 0)
            self.assertEqual(copy["feedback_arrivals"], 0)
            for key in ("cells", "edges", "topology"):
                baseline.pop(key)
                expanded.pop(key)
            self.assertEqual(expanded, baseline)

    def test_pending_and_accepted_ack_checkpoint_with_random_controller(self):
        pending = str(self.root / "pending.postcard")
        accepted = str(self.root / "accepted.postcard")
        with start("immediate") as request:
            issued = self.nonwait(request)
            action, step = issued["action"], issued["step"]
            self.assertEqual(request(save=pending), {"saved": True})
            self.confirm(request, step, action)
            self.assertEqual(request(save=accepted), {"saved": True})
            expected = request(**self.frames[1])
            tail = request(**self.frames[2])
        with process("--resume", pending) as request:
            self.confirm(request, step, action)
            self.assertEqual(request(**self.frames[1]), expected)
            self.assertEqual(request(**self.frames[2]), tail)
        with process("--resume", accepted) as request:
            self.assertFalse(
                request(ack={"step": step, "action": action})["acknowledged"]
            )
            self.assertEqual(request(**self.frames[1]), expected)
            self.assertEqual(request(**self.frames[2]), tail)


if __name__ == "__main__":
    unittest.main()
