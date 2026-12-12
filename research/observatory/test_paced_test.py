"""Synthetic fork and transfer recordings for paced_test."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from PIL import Image

from . import classroom, journal, paced_test as pt
from .test_delay_pixels import fixture
from .test_social_test import rewrite


def practice(path, arm, parent=None):
    path.mkdir()
    offset = 96 if parent else 0
    before = ["d"] if parent else []
    header = dict(keys=["a", "d"], window_us=50000, offset=offset, structure_at=offset)
    journal.store(path/"header.json.gz", header)
    actions = [dict(t=i, type=k, origin="extern", values=v) for i, (k, v) in enumerate(
        [("classroom", [arm]), ("keys", [classroom.KEYS[arm]]), ("keys", [])])]
    rows = []
    for i in range(96):
        t = 100+i*1050000
        start = (offset+i)*50000+1
        rows.append(dict(i=i, t=t, decided=t+1, start=start, end=start+49999, identical=True,
                         executed=before, keys=["d"], sent=["d"]))
        before = ["d"]
        for n, keys in enumerate([before, []], 2):
            actions.append(dict(t=t+n, origin="neuronal", type="keys", values=keys))
    rewrite(path/"journal.jsonl", rows)
    rewrite(path/"actions.jsonl", actions)
    (path/"model.nvm").write_bytes(path.name.encode())
    linked = arm == "interactive"
    meta = dict(completed=True, config=pt.CONFIG, mode="tap", act_every=1, delay=1.05, steps=96,
                observations=96, apps=["continue"], guest_devices=["dialog"], iso="fixture", binary="fixture",
                parent=str(parent) if parent else None, new_environment=bool(parent),
                parent_hash=journal.fingerprint(parent/"meta.json") if parent else None,
                social=dict(arm=arm, model="fixture" if linked else None, auto_send=4),
                native=dict(offset=offset+96, last_sent=before, sha256=journal.fingerprint(path/"model.nvm")),
                journal_sha256=journal.fingerprint(path/"journal.jsonl"))
    if linked:
        (path/"dialogue.jsonl").write_text("{}\n")
        meta["dialogue_sha256"] = journal.fingerprint(path/"dialogue.jsonl")
    journal.store(path/"meta.json", meta)
    return path


def experiment(root, drift=False):
    first = {arm: practice(root/arm, arm) for arm in ("free", "static", "interactive")}
    answers = dict(F=("---", "---"), S=("a--", "a--"), I=("a--", "d-d"), M=("-a-", "d--"))
    paths = []
    for arm, (one, two) in pt.PHASES.items():
        parent = practice(root/arm, two, first[one])
        for task, answer in zip(pt.TASKS, answers[arm], strict=True):
            path = root/(arm+task[-3:])
            image = Image.new("RGB", (1280, 800), "white")
            if task.endswith("did"):
                image.putpixel((287, 86), (0, 0, 0))
            images = [image]
            if drift and path.name == "Mdid":
                changed = image.copy()
                changed.putpixel((278, 86), (0, 0, 0))
                images = [image, changed]+[image]*6
            fixture(path, task, parent, images)
            meta = journal.validated(path)
            journal.store(path/"header.json.gz", dict(keys=["a", "d"], window_us=50000,
                                                       offset=192, structure_at=192))
            events = [r for r in map(json.loads, (path/"actions.jsonl").read_text().splitlines())
                      if r["origin"] == "extern"]
            rows = list(journal.entries(path))
            pending = ["d"]
            for i, r in enumerate(rows, 1):
                sent = [] if i % 8 or answer[i//8-1] == "-" else [answer[i//8-1]]
                end = (192+i)*50000
                r.update(start=end-49999, end=end, keys=sent, sent=sent, executed=pending)
                pending = sent
                for n, keys in enumerate([sent, []] if sent else [[]], 1):
                    events.append(dict(t=r["decided"]+n, type="keys", origin="neuronal", values=keys))
            rewrite(path/"journal.jsonl", rows)
            rewrite(path/"actions.jsonl", events)
            meta["native"].update(offset=216, last_sent=pending)
            meta.update(config=pt.CONFIG, guest_devices=["serial0"], isolated_test=True,
                        journal_sha256=journal.fingerprint(path/"journal.jsonl"))
            journal.store(path/"meta.json", meta)
            paths.append(path)
    return paths


class PacedTests(unittest.TestCase):
    def test_outcomes_and_pixel_mismatch_are_separate(self):
        with tempfile.TemporaryDirectory() as work:
            paths = experiment(Path(work), drift=True)
            data = pt.audit(paths)
            json.dumps(data, allow_nan=False)
            self.assertEqual(pt.GLYPH, (287, 86, 9, 18))
            self.assertEqual(data["same_task_mismatches"]["M-I"]["did"], [2])
            self.assertEqual(data["arms"]["M"]["pixels"]["non_glyph_windows"], [2])
            self.assertTrue(data["arms"]["I"]["pixels"]["all_glyph_only"])
            self.assertEqual(data["arms"]["I"]["first_order"], "ad")
            self.assertEqual(data["arms"]["M"]["totals"]["single_correct_late"], 1)
            self.assertEqual(data["arms"]["I"]["phases"][0], data["arms"]["M"]["phases"][0])
            self.assertEqual(data["comparisons"]["M-I"]["correct_at_8"], -1)
            self.assertEqual(data["comparisons"]["M-I"]["single_correct"], 1)
            self.assertEqual(data["comparisons"]["S-F"]["correct_at_8"], 1)

    def test_copied_interactive_directory_is_not_the_shared_run(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            paths = experiment(root)
            other = shutil.copytree(root/"interactive", root/"duplicate")
            journal.store(root/"M"/"meta.json", dict(journal.validated(root/"M"), parent=str(other)))
            for path in paths[-2:]:
                journal.store(path/"meta.json", dict(journal.validated(path),
                                                      parent_hash=journal.fingerprint(root/"M"/"meta.json")))
            with self.assertRaisesRegex(ValueError, "share the original"):
                pt.audit(paths)

    def test_chain_rejects_bad_copy_even_with_recomputed_hash(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            first = practice(root/"one", "interactive")
            second = practice(root/"two", "free", first)
            parent, _ = pt.phase(first, "interactive")
            meta = journal.validated(second)
            rows = list(journal.entries(second))
            rows[0]["executed"] = []
            rewrite(second/"journal.jsonl", rows)
            journal.store(second/"meta.json", dict(meta, journal_sha256=journal.fingerprint(second/"journal.jsonl")))
            with self.assertRaisesRegex(ValueError, "initial action copy"):
                pt.phase(second, "free", parent)
            (first/"model.nvm").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                pt.phase(first, "interactive")


class PanelTests(unittest.TestCase):
    def test_only_the_unchanging_clock_is_compared_for_a_new_word(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from PIL import Image
        from .instruction import check_start
        with TemporaryDirectory() as work:
            a, b = Path(work)/"ref.png", Path(work)/"camera.png"
            screen = Image.new("RGB", (1280, 800))
            screen.save(a)
            screen.putpixel((290, 90), (255, 255, 255))
            screen.save(b)
            check_start(b, a, panel_only=True)
            with self.assertRaises(ValueError):
                check_start(b, a)
            screen.putpixel((874, 0), (1, 0, 0))
            screen.save(b)
            with self.assertRaises(ValueError):
                check_start(b, a, panel_only=True)
