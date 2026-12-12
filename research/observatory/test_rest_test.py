"""Synthetic whole trials for the task-blind scale and keyboard criteria."""
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from . import journal, partner, rest_test as rt
from .test_delay_pixels import fixture
from .test_paced_test import practice
from .test_reply_pixels import screen
from .test_social_test import rewrite


def schedule(root):
    path = root/"report.json"
    journal.store(path, dict(selected=.5, order=[[0, 34, .5]], binary="fixture", journal="source"))
    return path


def dialogue(path, rows, meta):
    """Twenty-four synthetic submissions. The last has no subsequent sensor image."""
    room = meta["social"]
    room.update(teaching="correct", min_reply_ms=1200)
    (path/"frames").mkdir()
    images = []
    for labels in ("", "d", "dB"):
        ppm = path/"screen.ppm"
        Image.fromarray(screen(*labels)).save(ppm)
        images.append(journal.save_frame(path, ppm))
    events = [dict(t=0, type="start", model=room["model"], teaching="correct", min_reply_ms=1200)]
    for i, row in enumerate(rows, 1):
        row["image"] = images[0 if i <= 4 else 1 if i % 4 == 1 else 2]
        if i % 4:
            continue
        n = i//4
        stage, choices = partner.lesson("correct", "dddd", ["dddd"]*min(n-1, 4), n)
        received = row["decided"]+1
        due = received+1_200_000
        fields = dict(id=n, mode="external_ad_scaffold")
        events.extend([dict(type="request", received=received, t=received, text="dddd", stage=stage,
                            choices=choices, **fields),
                       dict(type="reply", ready=due-1, due=due, t=due, text=choices[0], fallback=None, **fields),
                       dict(type="shown", id=n, t=due+1)])
    events.append(dict(type="stop", t=events[-1]["t"]+1))
    rewrite(path/"dialogue.jsonl", events)
    meta["dialogue_sha256"] = journal.fingerprint(path/"dialogue.jsonl")


def save(path, config, rows, offset):
    meta = journal.validated(path)
    if not offset and meta["social"]["arm"] == "interactive":
        dialogue(path, rows, meta)
    journal.store(path/"header.json.gz", dict(keys=["a", "d"], window_us=50000,
                  offset=offset, structure_at=offset, groups=[4096, 256]+[0]*7+[2, 2],
                  cells=[[4352, 9], [4353, 9]]))
    (path/"windows").mkdir()
    for i, row in enumerate(rows):
        start = (offset+i)*50000+1
        keys = row["sent"]
        row.update(start=start, end=start+49999, motor=[keys.count("a"), keys.count("d")],
                   regions=[[0]]*9+[[len(keys)], [0]])
        journal.store(path/"windows"/f"{i}.json.gz", dict(events=[[start, 4352+(k=="d")] for k in keys]))
    rewrite(path/"journal.jsonl", rows)
    meta.update(config=config, journal_sha256=journal.fingerprint(path/"journal.jsonl"))
    meta["native"].update(offset=offset+len(rows), last_sent=rows[-1]["sent"])
    if offset:
        meta.update(isolated_test=True, act_every=1, guest_devices=["serial0"])
    journal.store(path/"meta.json", meta)


def sessions(root, name, arm):
    config = dict(rt.paced_test.CONFIG, motor_scale=(8 if arm == "R" else .5)/102, plastic=arm != "Z")
    source = practice(root/name, "interactive" if arm == "K" else "free")
    save(source, config, list(journal.entries(source)), 0)
    folders = []
    for task, word in zip(rt.TASKS, rt.WORDS, strict=True):
        folder = root/(arm+word)
        frame = Image.new("RGB", (1280, 800), "white")
        if word == "d7":
            frame.putpixel((278, 86), (0, 0, 0))
            if arm == "Z":
                frame.putpixel((0, 0), (0, 0, 0))
        fixture(folder, task, source, [frame])
        rows = list(journal.entries(folder))
        actions = [e for e in map(json.loads, (folder/"actions.jsonl").read_text().splitlines())
                   if e["origin"] == "extern"]
        prev = ["d"]
        for n, r in enumerate(rows):
            sent = [word[0]] if n == 1 else []
            r.update(sent=sent, keys=sent, executed=prev)
            prev = sent
            for i, codes in enumerate([sent, []] if sent else [[]], 1):
                actions.append(dict(t=r["decided"]+i, type="keys", values=codes, origin="neuronal"))
        rewrite(folder/"actions.jsonl", actions)
        save(folder, config, rows, 96)
        folders.append(folder)
    return folders


class RestTransferTests(unittest.TestCase):
    def test_complete_groups_skip_quiet_windows_but_keep_the_draft(self):
        data = rt.groups([dict(sent=[] if k == "-" else [k]) for k in "a-dadaadd-ad"])
        self.assertEqual(data["presses"], 10)
        self.assertEqual((data["balanced"], data["contributions"], data["alternating"]), (2, 2, 1))
        self.assertEqual((data["remainder"], data["remainder_count"]), ("ad", 2))
        self.assertEqual((data["switches"], data["transitions"], data["alternating_suffix"]), (7, 9, 3))
        self.assertEqual(rt.groups([])["alternating_suffix"], 0)

    def test_silence_tie_and_elapsed_pauses(self):
        def row(a, d):
            decision = rt.rest_audit.decision([a, d])
            return dict(decision, released=True, sent=decision["keys"])

        idle = row([], [])
        rows = [row([1], []), row([], [1])]+[idle]*21+[row([1], [1])]
        score = rt.score(rows, "a")
        self.assertTrue(score["technical"])
        self.assertTrue(score["first_correct"])
        self.assertFalse(score["exact_keys"])
        self.assertEqual(score["extra"], 1)
        self.assertEqual((score["trailing_silent"], score["trailing_no_press"]), (0, 22))
        none = rt.score([idle]*24, "a")
        self.assertIsNone(none["first_press"])
        self.assertEqual(none["trailing_silent"], 24)
        self.assertEqual(rt.first_change("a", "ad"), 2)
        self.assertIsNone(rt.first_change("dd", "dd"))

    def test_all_arms_and_single_pair_preserve_visual_uncertainty(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            report = schedule(root)
            paths = [p for name, label in rt.ARMS.items() for p in sessions(root, name, label)]
            data = rt.audit(paths, report)
            json.dumps(data, allow_nan=False)
            self.assertTrue(data["same_start"]["K-R"]["a7"])
            self.assertFalse(data["same_start"]["Z-F"]["d7"])
            self.assertFalse(data["arms"]["Z"]["training"]["plastic"])
            self.assertFalse(data["arms"]["Z"]["glyph_only"])
            taught = data["arms"]["K"]["training"]
            self.assertEqual(taught["visible"], 23)
            self.assertEqual(taught["outcomes"]["contributions"], 24)
            self.assertEqual(taught["turns"][-1]["submitted"], 96)
            self.assertIsNone(taught["turns"][-1]["visible_step"])
            self.assertNotIn("outcomes", data["arms"]["F"]["training"])
            self.assertEqual(data["arms"]["Z"]["training"]["groups"]["contributions"], 24)
            test = data["arms"]["R"]
            self.assertTrue(test["glyph_only"])
            self.assertEqual(test["first_output_change"], 2)
            self.assertEqual(test["first_press_change"], 1)
            self.assertTrue(test["both_exact_keys"])
            self.assertFalse(test["technical"])
            self.assertIsNone(test["tests"]["a7"]["visible_result"])
            self.assertEqual(test["tests"]["d7"]["trailing_silent"], 22)
            single = rt.audit(paths[-2:], report)
            self.assertIsNone(single["identical_starts"])
            with self.assertRaisesRegex(ValueError, "protocol"):
                rt.audit(paths[-2:], report, "F")

    def test_bad_calibration_or_reversed_tasks(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            report = schedule(root)
            paths = sessions(root, "pacestartF71", "R")
            with self.assertRaisesRegex(ValueError, "order"):
                rt.audit(paths[::-1], report)
            journal.store(report, dict(selected=3, order=[[0, 34, .5]], binary="fixture", journal="source"))
            with self.assertRaisesRegex(ValueError, "selection"):
                rt.audit(paths, report)
