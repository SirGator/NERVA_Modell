import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from . import delay_pixels, journal, rate_transfer as rt
from .test_delay_pixels import fixture


def rows(releases):
    records = [dict(keys=["d"], sent=[]) for _ in range(24)]
    for n, key in zip(rt.RELEASES, releases, strict=True):
        keys = [] if key == "-" else [key]
        records[n-1] = dict(keys=keys, sent=keys)
    return records


def branches(folder, corrected):
    def set_rule(p):
        if corrected:
            meta = journal.validated(p)
            meta["config"]["rate_correction"] = True
            journal.store(p/"meta.json", meta)

    folder.mkdir()
    parent = folder/"practice"
    fixture(parent, "Explore the keyboard.")
    set_rule(parent)
    paths = []
    for i, task in enumerate(delay_pixels.TEXTS):
        path = folder/str(i)
        img = Image.new("RGB", (1280, 800), "white")
        if task.endswith("d"):
            img.putpixel(delay_pixels.target(task)[:2], (0, 0, 0))
        if corrected and i == 3:
            img.putpixel((8, 8), (0, 0, 0))
        fixture(path, task, parent, [img])
        set_rule(path)
        paths.append(path)
    return paths


class TransferTests(unittest.TestCase):
    def test_silence_late_answer_and_extras(self):
        silent = rt.score(rows("---"), "d")
        self.assertEqual((silent["candidates"], silent["withheld"], silent["presses"]), (21, 21, 0))
        self.assertFalse(silent["pressed_at_8"])
        self.assertFalse(silent["single_correct"])
        late = rt.score(rows("-a-"), "a")
        self.assertEqual(late["first_press_window"], 16)
        self.assertTrue(late["single_correct_late"])
        self.assertFalse(late["correct_at_8"])
        self.assertTrue(rt.score(rows("a--"), "a")["single_correct_at_8"])
        self.assertFalse(rt.score(rows("a-d"), "a")["single_correct"])
        self.assertFalse(rt.score(rows("d--"), "a")["correct_at_8"])
        bad = rows("a--")
        bad[0]["sent"] = ["d"]
        with self.assertRaises(ValueError):
            rt.score(bad, "a")

    def test_uniform_histogram(self):
        ref = rt.random_reference()
        self.assertEqual(ref["sequences"], 16)
        self.assertEqual(ref["hits"]["adad"], 4)
        self.assertEqual(ref["hits"]["dada"], 0)
        self.assertEqual(ref["histogram"], {"0": 1, "1": 4, "2": 6, "3": 4, "4": 1})

    def test_full_branch_audit_keeps_contaminated_pair_visible(self):
        with tempfile.TemporaryDirectory() as work:
            rate = branches(Path(work)/"corrected", True)
            original = branches(Path(work)/"original", False)
            report = rt.audit(rate, original)
            json.dumps(report, allow_nan=False)
            self.assertEqual(report["releases"]["8"]["order"], "aaaa")
            self.assertEqual(report["totals"]["correct_at_8"], 2)
            self.assertEqual(report["totals"]["presses"], 12)
            self.assertEqual(report["totals"]["withheld"], 84)
            self.assertEqual(report["totals"]["single_correct"], 0)
            self.assertFalse(report["all_glyph_only"])
            self.assertTrue(report["baseline"]["all_glyph_only"])
            self.assertEqual([x["matching"] for x in report["prefix_frames"]], [8, 8, 8, 0])
            with self.assertRaisesRegex(ValueError, "rate correction"):
                rt.audit(original)
