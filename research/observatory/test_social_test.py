"""Synthetic isolated tests. No running observer, guest or language model."""
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from . import journal, social_test as st
from .test_delay_pixels import fixture


def rewrite(path, records):
    path.write_text("".join(journal.compact(r)+"\n" for r in records))


def pair(root, arm, answers, *, drift=False):
    training = root/arm
    fixture(training, "Explore the keyboard.")
    journal.store(training/"meta.json", dict(journal.validated(training), social=dict(arm=arm)))
    aim = Image.new("RGB", (1280, 800), "white")
    dim = aim.copy()
    dim.putpixel((278, 86), (0, 0, 0))
    tests = []
    for task, answer in zip(st.TASKS, answers, strict=True):
        folder = root/(arm+task[-3:])
        images = [aim if task.endswith("aim") else dim]
        if drift and task.endswith("dim"):
            other = dim.copy()
            other.putpixel((1100, 4), (0, 0, 0))
            images = [dim, other, aim]+[dim]*5
        fixture(folder, task, training, images)
        meta = journal.validated(folder)
        rows = list(journal.entries(folder))
        actions = [r for r in map(json.loads, (folder/"actions.jsonl").read_text().splitlines())
                   if r["origin"] == "extern"]
        pending = ["a"]
        for n, row in enumerate(rows, 1):
            if n % 8 == 0:
                code = answer[n//8-1]
                row["keys"] = [] if code == "-" else [code]
            sent = row["keys"] if n % 8 == 0 else []
            row.update(executed=pending, sent=sent)
            pending = sent
            for i, keys in enumerate([sent, []] if sent else [[]], 1):
                actions.append(dict(type="keys", values=keys, origin="neuronal", t=row["decided"]+i))
        rewrite(folder/"actions.jsonl", actions)
        rewrite(folder/"journal.jsonl", rows)
        meta["native"]["last_sent"] = pending
        meta.update(isolated_test=True, guest_devices=["serial0"],
                    journal_sha256=journal.fingerprint(folder/"journal.jsonl"))
        journal.store(folder/"meta.json", meta)
        tests.append(folder)
    return tests


class SocialTest(unittest.TestCase):
    def test_exact_contrasts_and_all_outcomes_despite_mismatch(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            folders = (pair(root, "free", ("---", "---"))
                       + pair(root, "static", ("a--", "a--"))
                       + pair(root, "interactive", ("a--", "d-d"))
                       + pair(root, "mixed", ("-a-", "d--"), drift=True))
            result = st.audit(folders)
            json.dumps(result, allow_nan=False)
            self.assertEqual(st.GLYPH, (278, 86, 9, 18))
            self.assertFalse(result["identical_prefixes"])
            self.assertFalse(result["all_glyph_only"])
            self.assertEqual(len(result["same_task_mismatches"]), 6)
            self.assertEqual(result["same_task_mismatches"]["M-F"], dict(aim=[], dim=[2, 3]))
            self.assertEqual(result["same_task_mismatches"]["I-S"]["dim"], [])
            mixed = result["arms"]["mixed"]
            self.assertEqual(mixed["pixels"]["non_glyph_windows"], [2])
            self.assertEqual(mixed["pixels"]["missing_contrast"], [3])
            self.assertEqual(mixed["totals"]["single_correct"], 2)
            self.assertEqual(mixed["totals"]["single_correct_late"], 1)
            for k, expected in {"S-F": (1, 1), "I-S": (1, 0), "M-I": (-1, 1)}.items():
                d = result["comparisons"][k]
                self.assertEqual((d["correct_at_8"], d["single_correct"]), expected)
            with self.assertRaisesRegex(ValueError, "distinct"):
                st.audit(folders[:2]*4)
            with self.assertRaisesRegex(ValueError, "task"):
                st.audit([folders[1], folders[0], *folders[2:]])
            frame = next((folders[0]/"frames").glob("*.png"))
            Image.new("RGB", (1280, 800), "black").save(frame)
            with self.assertRaisesRegex(ValueError, "changed model input"):
                st.audit(folders)

    def test_contamination_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            tests = pair(root, "free", ("a--", "d--"))
            path = tests[0]/"meta.json"
            original = journal.validated(tests[0])
            for edit in [dict(social={}), dict(isolated_test=False), dict(guest_devices=["dialog"])]:
                journal.store(path, {**original, **edit})
                with self.assertRaisesRegex(ValueError, "isolated"):
                    st.source(tests, "free")
            journal.store(path, dict(original, config=dict(original["config"], seed=7)))
            with self.assertRaisesRegex(ValueError, "configuration"):
                st.source(tests, "free")
            journal.store(path, original)
            for name in ("dialogue.jsonl", "partner.jsonl"):
                log = tests[1]/name
                log.touch()
                with self.assertRaisesRegex(ValueError, "isolated"):
                    st.source(tests, "free")
                log.unlink()
            parent, metas = st.source(tests, "free")
            rows = list(journal.entries(tests[0]))
            rows[0]["executed"] = []
            rewrite(tests[0]/"journal.jsonl", rows)
            journal.store(path, dict(original, journal_sha256=journal.fingerprint(tests[0]/"journal.jsonl")))
            with self.assertRaisesRegex(ValueError, "copy"):
                st.branch(tests[0], metas[0], parent, st.TASKS[0])
            (root/"free"/"model.nvm").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                st.source(tests, "free")
