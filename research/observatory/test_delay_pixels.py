"""Synthetic P6 fixtures for DELAY.md. No guest or research data needed."""
from hashlib import sha256
import json
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

from . import delay_pixels as dp, instruction, journal


def fixture(folder, text, parent=None, targets=None):
    folder.mkdir()
    (folder / "frames").mkdir()
    actions = []

    def emit(kind, values, t=None):
        actions.append(dict(type=kind, origin="extern" if t is None else "neuronal",
                            values=values, t=len(actions) if t is None else t))

    emit("document", ["open"])
    emit("compose", [])
    for code in instruction.keypresses(text):
        emit("keys", code)
        emit("keys", [])
    emit("save", [])
    for code in [["ctrl", "s"], ["ctrl", "a"], *instruction.keypresses(instruction.DOCUMENT), ["ret"]]:
        emit("keys", code)
        emit("keys", [])
    emit("handover", [])

    offset, count, period = (720, 24, 8) if parent else (0, 720, 1)
    header = dict(keys=["a", "d"], window_us=50000, groups=[4096], offset=offset, structure_at=offset)
    journal.store(folder / "header.json.gz", header)
    config = dict(seed=61, cells=256, architecture="cortical", fanout=4, distributed=True,
                  keyboard="ad", coding="poisson", resolution=64, rgb=False,
                  plastic=True, feedback=True, motor_scale=8/102)
    keys = []
    for frame in targets or []:
        ppm = folder / "test.ppm"
        frame.save(ppm)
        keys.append(journal.save_frame(folder, ppm))
    last = ["a"] if parent else []
    with (folder / "journal.jsonl").open("w") as stream:
        for i in range(count):
            now = 1000 + (800000 if parent else 200000)*i
            sent = [] if (i+1) % period else ["a"]
            start = (offset+i)*50000+1
            row = dict(i=i, keys=["a"], sent=sent, executed=last, t=now, decided=now+1,
                       start=start, end=start+49999, identical=True,
                       image=keys[i % len(keys)] if keys else None)
            print(json.dumps(row), file=stream)
            emit("keys", sent, now+2)
            if sent:
                emit("keys", [], now+3)
            last = sent
    with (folder / "actions.jsonl").open("w") as stream:
        for item in actions:
            print(json.dumps(item), file=stream)
    (folder / "model.nvm").write_bytes(b"synthetic-checkpoint")
    meta = dict(parent=str(parent) if parent else None, new_environment=bool(parent),
                parent_hash=journal.fingerprint(parent / "meta.json") if parent else None,
                document=dict(name="Aufgabe.txt", preopened=True, fixed_clock=True,
                              sha256=sha256(text.encode()).hexdigest()),
                completed=True, observations=count, steps=count, apps=["continue"],
                journal_sha256=journal.fingerprint(folder / "journal.jsonl"),
                native=dict(offset=offset+count, last_sent=last,
                            sha256=journal.fingerprint(folder / "model.nvm")),
                config=config, binary="fixture", iso="fixture", mode="tap",
                clock=0, delay=.8 if parent else .2, act_every=period)
    journal.store(folder / "meta.json", meta)


class DelayPixelsTests(unittest.TestCase):
    def test_predeclared_rectangles(self):
        self.assertEqual([dp.target(t) for t in dp.TEXTS],
                         [(260, 86, 9, 18)]*2 + [(332, 86, 9, 18)]*2)

    def test_bound_integrates_previous_rates_at_window_boundaries(self):
        a = np.array([4.], dtype=np.float32)
        b = np.array([9.], dtype=np.float32)
        def exact(t):
            return (1 + math.sqrt(1 - math.exp(-t))) / 2
        x, y = dp.prefix_bounds([(a, b), (a, a)])
        self.assertAlmostEqual(x["recorded_sequence_upper"], exact(.049999), places=14)
        self.assertAlmostEqual(y["constant_first_upper"], exact(.099999), places=14)
        self.assertAlmostEqual(y["recorded_sequence_upper"], exact(.05), places=14)
        x, y = dp.prefix_bounds([(a, a), (a, b)])
        self.assertEqual(y["constant_first_upper"], .5)
        self.assertAlmostEqual(y["recorded_sequence_upper"], exact(.049999), places=14)

    def test_four_forks_blink_clock_same_image_and_integrity_checks(self):
        with tempfile.TemporaryDirectory() as work:
            base = Path(work)
            training = base / "explore"
            fixture(training, "Explore the keyboard.")
            white = Image.new("RGB", (1280, 800), "white")
            mark = white.copy()
            mark.putpixel((260, 86), (0, 0, 0))
            nuisance = white.copy()
            for point in [(341, 91), (1140, 17), (900, 600)]:
                nuisance.putpixel(point, (0, 0, 0))
            stimuli = [[white], [mark], [white], [white, nuisance]]
            folders = [base / str(i) for i in range(4)]
            for p, text, frames in zip(folders, dp.TEXTS, stimuli, strict=True):
                fixture(p, text, training, frames)
            result = dp.audit(folders, [8, 64])
            json.dumps(result, allow_nan=False)
            clean, other = result["pairs"]
            self.assertTrue(clean["all_glyph_only"])
            self.assertEqual(len(clean["bounds"]), 2)
            self.assertEqual(clean["bounds"][0]["prefixes"][-1]["elapsed_us"], 399999)
            for row in clean["bounds"][0]["prefixes"]:
                self.assertAlmostEqual(row["constant_first_upper"], row["recorded_sequence_upper"])
                self.assertGreater(row["constant_first_upper"], .5)
            self.assertFalse(other["all_glyph_only"])
            self.assertEqual(other["missing_contrast"], list(range(1, 9)))
            self.assertEqual(other["non_glyph_windows"], [2, 4, 6, 8])
            changes = other["windows"][1]["difference"]
            self.assertEqual(changes["outside_roi"], 3)
            for field in ("clock_area", "caret_column", "other"):
                self.assertEqual(changes[field], 1)
            final = other["bounds"][0]["prefixes"][-1]
            self.assertEqual(final["constant_first_upper"], .5)
            self.assertGreater(final["recorded_sequence_upper"], .5)
            with self.assertRaises(ValueError):
                dp.audit(folders[::-1])
            frame = next((folders[0] / "frames").glob("*.png"))
            mark.save(frame)
            with self.assertRaisesRegex(ValueError, "journal frame changed"):
                dp.audit(folders)
            (training / "model.nvm").write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                dp.audit(folders)


if __name__ == "__main__":
    unittest.main()
