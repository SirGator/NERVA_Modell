"""Offline checks for the experiment boundary, reconstruction and external scoring."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from . import journal, live
from .probes import score
from .rig import Device
from .scale import margins
from .serve import Log


class ObservationTests(unittest.TestCase):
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
        device.direction(-1, 1, "neuronal")
        self.assertEqual(device.pointer, [0, 32767])
        live.apply(device, ["ret"], "neuronal", "pointer", 0.2)
        self.assertEqual([x["values"] for x in messages[-2:]], [["left", True], ["left", False]])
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
