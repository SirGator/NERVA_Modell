"""Small synthetic journals for the six balance conditions and repeats."""
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from . import journal, sensory_test as st
from .test_delay_pixels import fixture
from .test_paced_test import practice
from .test_social_test import rewrite


def finish(path, meta, offset, rows, events):
    routes = [[0, 0, 0.]]*121
    routes[11+9] = [3, 0, 2.5]
    graph = dict(routes=routes, synapses=3)
    journal.store(path/"header.json.gz", dict(initial=graph, offset=offset, structure_at=offset,
                                              keys=["a", "d"], window_us=st.WIDTH))
    (path/"windows").mkdir()
    for i, row in enumerate(rows):
        end = offset+i+1
        row.update(start=(end-1)*st.WIDTH+1, end=end*st.WIDTH, regions=[[1]]*11, spikes=11,
                   motor=[1, 0], structure=end % 20 == 0, synapses=3)
        if row["structure"]:
            journal.store(path/"windows"/f"{i}.json.gz", dict(structure=graph))
    rewrite(path/"journal.jsonl", rows)
    rewrite(path/"actions.jsonl", events)
    meta["native"].update(offset=offset+len(rows), last_sent=rows[-1]["sent"])
    meta.update(config=st.paced_test.CONFIG, journal_sha256=journal.fingerprint(path/"journal.jsonl"))
    journal.store(path/"meta.json", meta)
    return path


def training(path, condition, parent=None, offset=96):
    arm, lesson = st.ARMS[condition]
    practice(path, arm, parent)
    meta = journal.validated(path)
    meta["social"].update(min_reply_ms=1200, midpoint=48)
    if lesson and condition != "I":
        meta["social"]["teaching"] = lesson
    rows = list(journal.entries(path))
    events = st.social_train.read(path/"actions.jsonl")
    if condition == "B":
        meta["social"]["model"] = "fixture"
        (path/"dialogue.jsonl").write_text("{}\n")
        meta["dialogue_sha256"] = journal.fingerprint(path/"dialogue.jsonl")
        events[99:99] = [dict(t=rows[48]["t"]-3+i, type=kind, origin="extern", values=v)
                         for i, (kind, v) in enumerate([("classroom", ["solo"]),
                                                        ("keys", ["f1"]), ("keys", [])])]
    return finish(path, meta, offset, rows, events)


def branch(path, parent, order, offset=192, drift=False):
    white = Image.new("RGB", (1280, 800), "white")
    changed = white.copy()
    if drift:
        changed.putpixel((10, 10), (0, 0, 0))
    fixture(path, st.TASK, parent, [white]*3+[changed])
    meta = journal.validated(path)
    meta.update(act_every=4, isolated_test=True, guest_devices=["serial0"])
    rows = list(journal.entries(path))
    events = [r for r in st.social_train.read(path/"actions.jsonl") if r["origin"] == "extern"]
    pending = ["d"]
    for i, row in enumerate(rows, 1):
        key = "-" if i % 4 else order[i//4-1]
        sent = [] if key == "-" else [key]
        row.update(executed=pending, keys=["a"] if i % 4 else sent, sent=sent)
        pending = sent
        for n, keys in enumerate([sent, []] if sent else [[]], 1):
            events.append(dict(t=row["decided"]+n, type="keys", origin="neuronal", values=keys))
    return finish(path, meta, offset, rows, events)


def experiment(root):
    first = training(root/"start", "I", offset=0)
    tests, repeats = [], []
    orders = ("aa-dd-", "adadad", "---a-d", "ddaa--", "aaaa--", "------")
    for tag, order in zip(st.ARMS, orders, strict=True):
        stage = training(root/tag, tag, first)
        tests.append(branch(root/(tag+"test"), stage, order, drift=tag == "X"))
        if tag in ("K", "X"):
            free = training(root/(tag+"free"), "M", stage, 192)
            repeats.append(branch(root/(tag+"repeat"), free, "dada--", 288))
    return tests, repeats


class SensoryTest(unittest.TestCase):
    def test_outcomes_images_measurements_and_free_persistence(self):
        with tempfile.TemporaryDirectory() as work:
            tests, repeats = experiment(Path(work))
            data = st.audit(tests, repeats)
            json.dumps(data, allow_nan=False)
            self.assertEqual(data["primary"], ["M", "I", "K_late", "X_late"])
            self.assertEqual(data["secondary"], ["M", "D", "I", "K_late", "X_late"])
            self.assertFalse(data["identical_prefixes"])
            self.assertEqual(data["mismatches"]["X-M"], [4])
            self.assertEqual(data["mismatches"]["K-M"], [])
            self.assertEqual(data["persistence"]["K"]["primary"], [False, True])
            self.assertEqual(data["persistence"]["X"]["different_frames"], [4])
            self.assertEqual(data["arms"]["K"]["missing"], 2)
            self.assertEqual(data["arms"]["M"]["withheld"], 18)
            self.assertEqual(data["arms"]["D"]["release_order"], "adadad")
            self.assertEqual(data["arms"]["M"]["neural"]["weights"][-1]["window"], 8)
            self.assertEqual(data["arms"]["K_late"]["neural"]["weights"][-1]["window"], 12)
            for record in data["arms"].values():
                self.assertEqual([r["window"] for r in record["releases"]], list(st.SLOTS))
                self.assertEqual(record["neural"]["weights"][0]["core_to_motor_weight"], 2.5)
                self.assertEqual(record["neural"]["spikes"], 24*11)
                self.assertFalse(record["neural"]["final_weights_recorded"])
            with self.assertRaisesRegex(ValueError, "changed parent"):
                st.audit(tests, repeats[::-1])

    def test_changed_lesson_and_mixed_switch(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            first = training(root/"start", "I", offset=0)
            prior = journal.validated(first)
            demo = training(root/"demo", "D", first)
            with self.assertRaisesRegex(ValueError, "condition"):
                st.continuation(demo, first, prior, "K")
            mixed = training(root/"mixed", "B", first)
            events = st.social_train.read(mixed/"actions.jsonl")
            del events[99:102]
            rewrite(mixed/"actions.jsonl", events)
            with self.assertRaisesRegex(ValueError, "key|classroom"):
                st.continuation(mixed, first, prior, "B")

    def test_unreleased_taps_cannot_score(self):
        rows = [dict(keys=["a"], sent=["a"], spikes=1, motor=[1, 0])]*24
        with self.assertRaisesRegex(ValueError, "release at 1"):
            st.score(rows)
