"""Offline tests, including a tiny native replay when the examples are built."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import product
import json
import os
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from . import glyph_probes as gp, journal, probes


def sequence(*keys):
    return [dict(keys=[key] if key else [], motor=[int(key == "a"), int(key == "d")])
            for key in list(keys) + [None]*(gp.HORIZON-len(keys))]


class GlyphTests(unittest.TestCase):
    def test_strict_motor_criterion_requires_all_contexts_and_control_advantage(self):
        def result(initial, final):
            return dict(summary=[dict(through4=dict(observed=dict(correct=n)))
                                 for n in (initial, 0, final)])
        runs = {f"{s}-{a}": result(4, 5) for s, a in product(gp.SEEDS, gp.ARMS)}
        runs["51-full"] = result(4, 6)
        runs["52-full"] = result(6, 6)
        runs["53-full"] = result(4, 6)
        runs["53-static"] = result(4, 6)
        scores = gp.comparison(runs)
        self.assertTrue(scores[51]["passes"])
        self.assertFalse(scores[52]["passes"])
        self.assertFalse(scores[53]["passes"])
        runs["51-full"] = result(2, 5)
        for arm in gp.ARMS[1:]:
            runs[f"51-{arm}"] = result(0, 0)
        self.assertFalse(gp.comparison(runs)[51]["passes"])

    def test_scoring_silence_first_press_and_all_swaps(self):
        blank = sequence()
        a = sequence("a", "d")
        d = sequence(None, "d", "a")
        responses = [a, d, blank, blank, blank, blank,
                     d, a, blank, blank, blank, blank,
                     a, blank, blank, blank, blank, blank]
        one = gp.score(responses, 1)
        four = gp.score(responses, 4)
        self.assertEqual(one["observed"], {"correct": 2, "both": 0})
        self.assertEqual(four["observed"], {"correct": 3, "both": 1})
        self.assertEqual(four["swapped_targets"], {"correct": 2, "both": 1})
        self.assertEqual(len(four["exact_label_null"]), 8)
        self.assertEqual(four["null_mean"], {"correct": 2.5, "both": 1.0})
        self.assertIsNone(one["contexts"]["normal"]["first"]["d"])
        self.assertEqual(four["contexts"]["normal"]["first"]["d"], "d")
        self.assertEqual(four["contexts"]["normal"]["keys"],
                         dict(ad=True, distinct_pairs=9, total_pairs=15))
        self.assertEqual(one["contexts"]["shift"]["keys"]["distinct_pairs"], 5)
        self.assertFalse(four["contexts"]["shift"]["observed"]["d"])

    def test_inspect_spikes_separately_and_reject_invalid_controls(self):
        rows = [sequence() for _ in range(18)]
        panel = dict(intact=dict(ids=[], responses=rows),
                     no_vision=dict(ids=[12], responses=deepcopy(rows)))
        rows[0][1]["motor"] = [2, 2]
        panel["sham"] = deepcopy(panel["intact"])
        gp.audit_panel(panel)
        result = gp.score(rows, gp.HORIZON)["contexts"]["normal"]
        self.assertFalse(result["keys"]["ad"])
        self.assertTrue(result["motor"]["ad"])
        for branch in ("sham", "no_vision"):
            bad = deepcopy(panel)
            bad[branch]["responses"][-1] = sequence("d")
            with self.assertRaises(ValueError):
                gp.audit_panel(bad)
        panel["no_vision"]["responses"].pop()
        with self.assertRaises(ValueError):
            gp.audit_panel(panel)

    def test_swapping_only_copies_and_preserving_motor_feedback(self):
        cfg = dict(feedback=True, plastic=True, seed=51, verify=True)
        h = [dict(frame=str(i), feedback=k) for i, k in enumerate([[], ["a"], ["d"]])]
        for arm, expected in (("swapped", [[], ["d"], ["a"]]), ("nocopy", [[], [], []]),
                              ("full", [[], ["a"], ["d"]]), ("static", [[], ["a"], ["d"]])):
            plan = gp.plan_for(cfg, h, [], 52, arm)
            self.assertEqual([r["feedback"] for r in plan["history"]], expected)
            self.assertEqual([r["frame"] for r in plan["history"]], ["0", "1", "2"])
            self.assertEqual(plan["settings"],
                             dict(feedback=True, plastic=arm != "static", seed=52, verify=False))
        self.assertEqual(h[1]["feedback"], ["a"])
        self.assertTrue(cfg["verify"])

    @unittest.skipUnless(probes.BINARY.is_file() and journal.BINARY.is_file(),
                         "requires release examples observe and intervene")
    def test_tiny_native_history_and_reference_mismatch(self):
        # Synthetic pixels exercise the test harness only. They are never research data.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "frames").mkdir()
            for n, (c, g) in enumerate(product(gp.CONTEXTS, gp.GLYPHS)):
                p = root / "probes" / c / f"{g}.ppm"
                p.parent.mkdir(parents=True, exist_ok=True)
                Image.new("RGB", (8, 8), (0, n, 0)).save(p)
            frame = root / "camera.ppm"
            Image.new("RGB", (8, 8), (8, 12, 72)).save(frame)
            key = journal.save_frame(root, frame)
            cfg = dict(seed=51, cells=8, resolution=8, rgb=False, coding="poisson",
                       keyboard="ad", plastic=True, feedback=True, fanout=4,
                       architecture="cortical", distributed=True)
            log = root / "journal.jsonl"
            with journal.process(cfg) as (_, query, _), log.open("w") as stream:
                prev = []
                for i in range(240):
                    r = query(dict(frame=str(frame), feedback=prev))
                    print(json.dumps(dict(i=i, image=key, executed=prev,
                                          keys=r["keys"], motor=r["motor"])), file=stream)
                    prev = r["keys"]
            journal.store(root / "meta.json",
                          dict(completed=True, journal_sha256=journal.fingerprint(log), config=cfg,
                               steps=240, apps=["continue"], observations=240, parent=None,
                               binary=journal.fingerprint()))
            target = root / "result"
            previous = os.umask(0o077)
            try:
                with redirect_stdout(StringIO()):
                    gp.run(root, target, 2)
            finally:
                os.umask(previous)
            report = json.loads((target / "report.json").read_text())
            self.assertTrue(report["complete"])
            self.assertEqual(len(report["runs"]), 12)
            self.assertEqual([k for k, v in report["runs"].items() if v["reference"]], ["51-full"])
            for tag, result in report["runs"].items():
                self.assertEqual([p["n"] for p in result["summary"]], [0, 60, 240])
                self.assertEqual(result["sha256"], journal.fingerprint(target / f"{tag}.json.gz"))
            _, rows, hist, stimuli, _ = gp.prepare(root, root)
            plan = gp.plan_for(cfg, hist, stimuli, 51, "full")
            rows[-1]["motor"] = [-1, -1]
            with self.assertRaisesRegex(ValueError, "diverged from the reference"):
                gp.trial(target, "broken", plan, rows, True)
            rows[0]["executed"] = ["a"]
            log.write_text("".join(json.dumps(r)+"\n" for r in rows))
            meta = json.loads((root / "meta.json").read_text())
            meta["journal_sha256"] = journal.fingerprint(log)
            journal.store(root / "meta.json", meta)
            with self.assertRaisesRegex(ValueError, "executed copy"):
                gp.prepare(root, root)


if __name__ == "__main__":
    unittest.main()
