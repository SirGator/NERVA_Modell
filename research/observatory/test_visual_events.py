from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from . import journal, visual_events


def run(folder, positions):
    folder.mkdir()
    (folder / "frames").mkdir()
    rows = []
    for i, position in enumerate(positions):
        frame = Image.new("RGB", (10, 10), (230, 230, 230))
        if position is not None:
            x, y = position
            frame.putpixel((x, y), (4, 17, 74))
            frame.putpixel((x+1, y+1), (255, 0, 0))
        ppm = folder / "test.ppm"
        frame.save(ppm)
        image = journal.save_frame(folder, ppm)
        rows.append(dict(i=i, start=50_000*i+1, end=50_000*(i+1),
                         sent=["f7"] if i == 1 else [], image=image))
    log = folder / "journal.jsonl"
    log.write_text("".join(journal.compact(row) + "\n" for row in rows))
    journal.store(folder / "meta.json", dict(
        completed=True, observations=len(rows), steps=len(rows), apps=["continue"],
        journal_sha256=journal.fingerprint(log),
    ))
    return rows


class VisualEventsTests(unittest.TestCase):
    def test_persistent_episode_can_move_and_reports_the_preceding_action(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "run"
            rows = run(folder, [None, None, (2, 3), (6, 8), None, (4, 5), None, (2, 2), (2, 2)])
            sample = visual_events.marker("dialog", folder, 2, (2, 3, 4, 5))
            result = visual_events.audit(folder, [sample])
            first, second = result["episodes"]["dialog"]
            self.assertEqual((first["first_index"], first["last_index"]), (2, 3))
            self.assertEqual(first["first_location"], (2, 3))
            self.assertEqual(first["preceding_action"], dict(
                index=1, frame=rows[1]["image"], sent=["f7"],
            ))
            self.assertFalse(first["present_at_end"])
            self.assertEqual((second["first_index"], second["last_index"]), (7, 8))
            self.assertTrue(second["present_at_end"])

    def test_left_censor_and_frame_integrity(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "run"
            rows = run(folder, [(1, 1), (1, 1), None])
            sample = visual_events.marker("dialog", folder, 0, (1, 1, 3, 3))
            first, = visual_events.audit(folder, [sample])["episodes"]["dialog"]
            self.assertIsNone(first["preceding_action"])
            broken = folder / "frames" / (rows[2]["image"] + ".png")
            Image.new("RGB", (10, 10), "green").save(broken)
            with self.assertRaisesRegex(ValueError, "changed model input"):
                visual_events.audit(folder, [sample])

    def test_match_does_not_wrap_the_screen_edge(self):
        sample = visual_events.Marker("test", 2, (b"abcdef", b"ghijkl"), 0, {})
        pixels = b"000000000abcdef000000ghijkl000000000"
        self.assertIsNone(visual_events.locate(pixels, (4, 3), sample))
