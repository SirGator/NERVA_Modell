"""Offline checks for the experiment boundary, reconstruction and external scoring."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from . import instruction, journal, live
from .gain import decisions, initial_contacts
from .probes import score
from .rig import Device
from .scale import margins
from .serve import Log


class ObservationTests(unittest.TestCase):
    def test_guest_requires_the_recorded_library_image(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            iso = root / "boot.iso"
            library = root / "library.img"
            state = root / "guest"
            iso.write_bytes(b"fixture")
            library.write_bytes(b"replacement")
            state.mkdir()
            (state / "machine.qcow2").touch()
            digest = sha256(b"original").hexdigest()
            (state / "library.sha256").write_text(digest + "\n")
            command = ["bash", str(Path(__file__).with_name("guest.sh")), str(iso), str(state)]
            wrong = subprocess.run(command + ["--library", str(library)], capture_output=True,
                                   text=True, timeout=15)
            omitted = subprocess.run(command, capture_output=True, text=True, timeout=15)
            self.assertNotEqual(wrong.returncode, 0)
            self.assertIn("Library image differs", wrong.stderr)
            self.assertNotEqual(omitted.returncode, 0)
            self.assertIn("Restore this guest with its library image", omitted.stderr)
            self.assertEqual((state / "library.sha256").read_text().strip(), digest)

    def test_external_match_checks_pixels_not_file_encoding(self):
        with tempfile.TemporaryDirectory() as temp:
            frame, other = Path(temp)/"frame.ppm", Path(temp)/"setup.png"
            sample = Image.new("RGB", (20, 10), (200, 190, 180))
            sample.save(frame)
            sample.save(other)
            instruction.check_start(frame, other)
            sample.putpixel((15, 5), (201, 190, 180))
            sample.save(other)
            with self.assertRaises(ValueError):
                instruction.check_start(frame, other)

    def test_instruction_cannot_request_application_launch_or_replace_restart(self):
        opts = argparse.Namespace(task="OPEN HOME", apps=None)
        self.assertEqual(live.schedule(opts, None), ("OPEN HOME", ["continue"]))
        with self.assertRaises(ValueError):
            live.schedule(opts, dict(task="OTHER"))
        for invalid in ("", "HOME\n", "%H", "foo", "A"*241):
            with self.assertRaises(ValueError):
                live.schedule(argparse.Namespace(task=invalid, apps=None), None)
        with self.assertRaises(ValueError):
            live.schedule(argparse.Namespace(task="OPEN HOME", apps=["thunar"]), None)
        self.assertEqual(live.schedule(argparse.Namespace(task=None, apps=None), dict(task="OPEN HOME")),
                         ("OPEN HOME", ["continue"]))

    def test_independent_desktop_keeps_all_application_choices_in_the_model(self):
        opts = argparse.Namespace(task=None, apps=None, independent_desktop=True)
        self.assertEqual(live.schedule(opts, None), (None, ["continue"]))
        for option, value in (("apps", ["thunar"]), ("preopened", True),
                              ("glyph_session", True), ("social", "interactive")):
            bad = argparse.Namespace(**(vars(opts) | {option: value}))
            with self.subTest(option=option), self.assertRaises(ValueError):
                live.schedule(bad, None)
        prior = dict(protocol="independent-desktop")
        resume = argparse.Namespace(task=None, apps=None)
        self.assertEqual(live.schedule(resume, prior), (None, ["continue"]))
        resume.apps = ["mousepad"]
        with self.assertRaises(ValueError):
            live.schedule(resume, prior)

    def test_modifier_requires_sole_lead_on_external_profile(self):
        layout = ["a", "shift", "ctrl"] + sorted(live.MODIFIERS - {"shift", "ctrl"}) + list(map(str, range(96)))
        for leading, expected in [([5, 5, 5], ["a"]), ([4, 5, 5], ["a"]),
                                  ([4, 5, 3], ["shift", "a"]), ([5, 3, 4], ["a"])]:
            row = dict(keys=["shift", "ctrl", "a"], motor=leading+[0]*102)
            self.assertEqual(live.physical_channels("desktop-peak", layout, row), expected)
            self.assertEqual(live.physical_channels("desktop", layout, row), row["keys"])

    def test_measured_distributed_contacts_and_ceiling(self):
        routes = [[0, 0, 0.] for _ in range(121)]
        header = dict(groups=[768] + [32]*8 + [7, 7], inhibitory=51,
                      initial=dict(routes=routes))
        routes[9][0] = 100  # Non-core sources cannot change the denominator.
        routes[1 * 11 + 9][0] = 103
        routes[8 * 11 + 9][0] = 100
        self.assertEqual(initial_contacts(header), 29)
        for invalid in [101, 149]:
            routes[8 * 11 + 9][0] = invalid
            with self.assertRaises(ValueError):
                initial_contacts(header)
        header.update(groups=[768] + [125000]*8 + [7, 7], inhibitory=200000)
        self.assertEqual(initial_contacts(header), 36)
        counts = decisions([dict(motor=[x]*7, keys=[]) for x in (2, 4, 5)] +
                           [dict(motor=[3]+[2]*6, keys=["left"])])
        self.assertEqual(counts, dict(weak=1, tied=2, at_ceiling=1, decided=1,
                                      channels=1, actions={"left": 1}))
        with self.assertRaises(ValueError):
            decisions([dict(motor=[5]*7, keys=["left"])])

    def test_lossless_history_detects_corruption_and_truncation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "frames").mkdir()
            ppm = root / "frame.ppm"
            Image.new("RGB", (4, 5), (1, 23, 100)).save(ppm)
            key = journal.save_frame(root, ppm)
            self.assertEqual(key, journal.save_frame(root, ppm))
            out = root / "restored.ppm"
            journal.restore_frame(root, key, out)
            self.assertEqual(ppm.read_bytes(), out.read_bytes())
            with self.assertRaises(ValueError):
                journal.restore_frame(root, "../unsafe", out)
            Image.new("RGB", (4, 5), (0, 0, 0)).save(root / "frames" / (key + ".png"))
            with self.assertRaises(ValueError):
                journal.restore_frame(root, key, out)

            log = root / "journal.jsonl"
            log.write_text('{"i":0}\n')
            meta = dict(completed=True, journal_sha256=journal.fingerprint(log), steps=1,
                        apps=["continue"], observations=1)
            journal.store(root / "meta.json", meta)
            self.assertEqual(journal.validated(root), meta)
            log.write_text("")
            with self.assertRaises(ValueError):
                journal.validated(root)
            log.write_text('{"i":1}\n')
            with self.assertRaises(ValueError):
                list(journal.entries(root))

    def test_read_only_viewer_waits_for_complete_lines(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "journal.jsonl"
            log = Log(path)
            self.assertEqual(log.count(), 0)
            path.write_bytes(b'{"i":0}\n{"i":')
            self.assertEqual(log.count(), 1)
            with self.assertRaises(IndexError):
                log.range(0, 1)
            with path.open("ab") as out:
                out.write(b'1}\n')
            self.assertEqual(json.loads(log.range(0, 1)), [dict(i=0), dict(i=1)])
            with self.assertRaises(IndexError):
                log.range(-1, 1)

    @patch("observatory.rig.request")
    def test_held_keys_and_pointer_edges(self, request):
        messages = []
        device = Device(None, messages.append)
        device.set_keys(["ctrl", "a", "a"], "neuronal")
        device.set_keys(["ctrl"], "neuronal")
        device.release()
        self.assertEqual([x["values"] for x in messages], [["ctrl", "a"], ["ctrl"], []])
        self.assertEqual([len(c.kwargs["events"]) for c in request.call_args_list], [2, 1, 1])
        request.return_value = [dict(absolute=True, current=True)]
        device.configure_pointer([100, 32000])
        self.assertFalse(device.direction(-1, 1, "neuronal"))
        self.assertEqual(device.pointer, [0, 32767])
        self.assertTrue(device.direction(0, 1, "neuronal"))
        self.assertEqual(live.apply(device, ["kp_2"], "neuronal", "desktop", 0.2), "kp_2")
        self.assertIsNone(live.apply(device, ["kp_8"], "neuronal", "desktop", 0.2))
        self.assertEqual(journal.observation("frame.ppm", ["kp_2"], "kp_2"),
                         dict(frame="frame.ppm", feedback=["kp_2"], blocked_motion="kp_2"))
        live.apply(device, ["ret"], "neuronal", "pointer", 0.2)
        self.assertEqual([x["values"] for x in messages[-2:]], [["left", True], ["left", False]])
        self.assertFalse(device.buttons)
        live.apply(device, ["kp_5"], "neuronal", "desktop", 0.2)
        self.assertEqual([x["values"] for x in messages[-3:]], [[], ["left", True], ["left", False]])
        self.assertFalse(device.buttons)
        request.return_value = [dict(absolute=False, current=True)]
        with self.assertRaises(RuntimeError):
            device.configure_pointer([100, 100])

    def test_non_aligned_checkpoint_retains_last_actual_structure(self):
        config = {"seed": 42}
        header = {"initial": "new"}
        meta = dict(config=config, parent=None, binary="hash", observations=3)
        samples = [({}, dict(structure=s, keys=[str(i)])) for i, s in enumerate([None, "saved", None])]
        with patch.object(journal, "validated", return_value=meta), \
                patch.object(journal, "fingerprint", return_value="hash"), \
                patch.object(journal, "replay", return_value=samples):
            self.assertEqual(live.restore_model(Path("."), None, header, config), ["2"])
            self.assertEqual(header, {"initial": "saved", "offset": 3, "structure_at": 2})
            with self.assertRaises(ValueError):
                live.restore_model(Path("."), None, header, {"seed": 43})

    def test_strict_matching_and_failed_sham(self):
        def probe(labels):
            return {"responses": [[dict(keys=[label])] for label in labels]}
        self.assertEqual(margins(probe("abcabc"), "keys"), [1]*6)
        self.assertEqual(margins(probe("aaaaaa"), "keys"), [0]*6)
        self.assertEqual(margins(probe("abcbca"), "keys"), [-1]*6)
        panel = dict(intact=probe("abc"), sham=probe("abc"), no_vision=probe("aaa"))
        self.assertEqual(score(panel, "keys", regions=False), dict(pairs=3, visible=3, cut=0))
        panel["sham"] = probe("aba")
        with self.assertRaises(ValueError):
            score(panel, "keys", regions=False)
