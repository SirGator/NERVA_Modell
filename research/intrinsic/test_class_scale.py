"""Short local fixtures only. No QEMU, neural states, model endpoint or GPU."""
from contextlib import contextmanager, nullcontext, redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from . import class_scale as c


def output(cells, tick, keys):
    return dict(neurons=cells+260, bins=[{}]*4, keys=keys, motor=[0, 0],
                start=tick*10_000+1, end=(tick+4)*10_000)


def parent(folder):
    (folder/"states").mkdir(parents=True)
    with (folder/"journal.jsonl").open("x") as stream:
        for trial, cells in c.TRIALS.items():
            (folder/"states"/f"{trial}-1.nvm").write_text("small fixture")
            sent = []
            for slot in range(12):
                previous, sent = sent, ["d"] if trial == 0 else []
                row = dict(trial=trial, cycle="a", slot=slot, seed=71, cells=cells,
                           sent=sent, executed=previous, net=output(cells, slot*4, sent))
                print(json.dumps(row), file=stream)
    meta = dict(protocol="H100", plan=c.hundred.plan(), seed=71, completed=1, iso="iso",
                dims={"cell": 44}, binary=c.journal.fingerprint(folder/"states/0-1.nvm"),
                hashes={"journal.jsonl": c.journal.fingerprint(folder/"journal.jsonl")})
    c.journal.store(folder/"meta.json", meta)
    return c.read(folder/"meta.json")


class Protocol(unittest.TestCase):
    def test_order_and_prerequisite(self):
        names = [f.name for f in c.PLAN]
        self.assertEqual(len(set(names)), 12)
        index = dict(plan=names, runs=names[:4])
        with self.assertRaises(ValueError):
            c.selection("blind", index)
        index["teaching_completed"] = 1
        self.assertEqual(c.selection("blind", index), c.BLIND)
        self.assertEqual({f.tick for f in c.BLIND}, {112})
        self.assertTrue(all(f.name.startswith("teach-") for f in c.CLASSES))
        for text in c.TASKS.values():
            c.instruction.validate(text)
        index["runs"].reverse()
        with self.assertRaises(ValueError):
            c.selection("blind", index)

    def test_mismatched_history(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            meta = parent(path)
            fork = c.CLASSES[0]
            self.assertEqual(c.guard_history(path, meta, fork)[1], ["d"])
            meta["plan"][0][1] = "d"
            with self.assertRaises(ValueError):
                c.guard_history(path, meta, fork)
            meta["plan"][0][1] = "a"
            (path/"journal.jsonl").write_text("")
            with self.assertRaises(ValueError):
                c.guard_history(path, meta, fork)

    def test_unexpected_action_never_reaches_device(self):
        device = Mock()
        fork = c.CLASSES[0]
        with patch.object(c, "request"):
            with self.assertRaises(ValueError):
                c.observations(fork, None, "frame.ppm", Mock(), Mock(), device,
                               lambda *_: output(fork.cells, 48, ["ret"]), [], io.StringIO())
        device.tap.assert_not_called()

    def test_all_branches_using_only_fakes(self):
        clock = [1_000_000]
        loads, copies, taps, sessions = [], [], [], []

        def advance(s):
            clock[0] += round(s * 1e6)

        @contextmanager
        def process(binary, n, old, save, *, expected_tick):
            loads.append((old.name, expected_tick, bool(save)))
            seen = []
            copies.append(seen)

            def query(frame, previous):
                tick = expected_tick + 4*len(seen)
                seen.append(previous)
                advance(2.1 if n == 100_000_000 else .01)
                return output(n, tick, ["a"] if len(seen) % 2 == 0 else [])

            yield {"pid": 42, "peak": n*44}, query
            if save:
                save.write_text("checkpoint")

        @contextmanager
        def room(state, folder, device, args, setup):
            sessions.append("teacher" if setup else "blind")
            if setup:
                (folder/"dialogue.jsonl").touch()
            yield

        class Camera:
            def __init__(self, state, folder):
                self.start = clock[0]
                (folder/"clock.jsonl").touch()
                (folder/"guest.mp4").touch()

            def capture(self):
                return nullcontext()

            def check(self):
                pass

        def present(device, text, frame, **kw):
            self.assertTrue(kw["preopened"] and kw["fixed_clock"])
            if kw["match_start"]:
                self.assertEqual(kw["match_start"].read_text(), text)
            (kw["evidence"]/"start.png").write_text(text)

        with TemporaryDirectory() as temp:
            base = Path(temp)
            src, dst = base/"H100", base/"H101"
            info = parent(src)
            exe = src/"states/0-1.nvm"
            panel = base/"clock.png"
            panel.touch()
            (base/"iso.sha256").write_text("iso")
            with redirect_stdout(io.StringIO()), patch.object(c.os, "umask"), \
                    patch.object(c.hundred, "sizes", return_value=info["dims"]), \
                    patch.object(c.hundred, "budget", return_value={"disk": 30*c.hundred.GIB}), \
                    patch.object(c.hundred, "process", process), patch.object(c, "Recorder", Camera), \
                    patch.object(c, "session", return_value=nullcontext()), patch.object(c, "snapshot"), \
                    patch.object(c, "request"), patch.object(c.journal, "save_frame", return_value="frame"), \
                    patch.object(c, "Resources", return_value=Mock(read=lambda: {})), \
                    patch.object(c, "room_config", return_value=(None, {"auto_send": 4})), \
                    patch.object(c.classroom, "session", room), \
                    patch.object(c.classroom, "check_device", return_value=[]), \
                    patch.object(c.instruction, "present", present), patch.object(c.time, "sleep", advance), \
                    patch.object(c, "now", lambda: clock[0]), \
                    patch.object(c.Device, "tap", lambda self, key, src, delay: taps.append((key, src))):
                c.run("teach", src, dst, exe, base, 19872, None)
                c.run("blind", src, dst, exe, base, 19872, panel)
            self.assertEqual(sessions, ["teacher"]*4 + ["blind"]*8)
            self.assertEqual([q[0] for q in copies], [["d"], ["d"], [], []] + [["a"]]*8)
            self.assertEqual(loads[4:], [("model.nvm", 112, False)]*8)
            self.assertEqual(taps, [(["a"], "neuronal")]*(4*8 + 8*3))
            self.assertEqual(c.read(dst/"meta.json")["runs"], [f.name for f in c.PLAN])
            for fork in c.PLAN:
                rows = list(map(json.loads, (dst/fork.name/"journal.jsonl").read_text().splitlines()))
                self.assertEqual(len(rows), fork.steps)
                self.assertIn("final_image", rows[-1])
                for a, b in zip(rows, rows[1:]):
                    self.assertGreaterEqual(b["t"]-a["t"], 1_800_000)
                    if not fork.task:
                        self.assertGreaterEqual(b["t"]-a["released"], 1_800_000)
                    self.assertEqual(a["sent"], b["executed"])
