"""Protocol invariants, clean comparisons, stream controls and local CLI integration."""

from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import numpy as np
from capability_lab.choice import call
from capability_lab.experiment import read
from .assessment import paired
from .ask import TITLES, locked
from .corpus import Utterance, words, partition, strict, sample
from .features import features, choose
from .peaks import all_orders
from .storage import SEEDS, pairs, world, plan


class Protocol(unittest.TestCase):
    def test_exact_address_is_an_encoding(self):
        items = [
            Utterance(str(k), s)
            for k, s in enumerate(["Grüße, ÖL!", "GRÜSSE o\u0308l", "Öl Grüße"])
        ]
        model = dict(mode="W", vocabulary=[""])
        x, y, z = pairs(items, model)
        self.assertEqual(words(items[0].text), ["grüsse", "öl"])
        self.assertEqual(x, y)
        self.assertEqual(x[0], z[0])
        self.assertNotEqual(y[1], z[1])
        self.assertEqual(features("a b a", "P"), features("a b a b a", "P"))

    def test_matched_bootstrap(self):
        result = paired(np.array([1, 0, 1]), np.array([0, 1, 1]), ["a", "a", "b"])
        self.assertEqual(result["interval"], [0, 0])
        self.assertEqual([result["gain"], result["loss"]], [1, 1])

    def test_development_ties(self):
        x = dict(correct=8, epoch=3, inputs=8, mode="D", rule="margin", readout="raw")
        y = dict(x, epoch=1)
        self.assertEqual(choose([x, y]), y)

    def test_retractions_and_updates(self):
        for seed in SEEDS:
            task, phases, meta = world(seed)
            g = meta["groups"]
            self.assertEqual(sorted(g["initial"] + g["stable"] + g["b"] + g["c"]), list(range(256)))
            self.assertEqual(len(task["lessons"]), 128)
            self.assertEqual([len(x["lessons"]) for x in phases], [96, 64, 16])
            counts = Counter(tuple(cue[1]) for cue, t in phases[0]["lessons"])
            self.assertEqual(Counter(counts.values()), {1: 48, 3: 16})
            self.assertEqual(sum(a != b for a, b in zip(meta["rule"], meta["after"])), 32)

    def test_all_prefixes(self):
        hist = all_orders()
        self.assertEqual(sum(hist.values()), 12870)
        self.assertEqual(hist["32"], 1430)
        self.assertEqual(hist["40"], 1)

    def test_existing_folder_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "other"
            f.write_bytes(b"keep")
            with self.assertRaises(ValueError), locked(Path(d), "x", True):
                self.fail()
            self.assertEqual(f.read_bytes(), b"keep")

    @unittest.skipUnless(os.getenv("MASSIVE_DE"), "needs pinned corpus")
    def test_splits(self):
        root = Path(os.environ["MASSIVE_DE"])
        a, n, y = partition(root, "train", True)
        d, _, _ = partition(root, "validation")
        t, _, blind = partition(root, "test")
        self.assertIsNone(blind)
        self.assertEqual(set(n), set(TITLES))
        self.assertEqual(set(y.values()), set(range(60)))
        self.assertEqual([len(a), len(d), len(t)], [11514, 2033, 2974])
        chosen = strict(root)
        self.assertEqual(len(chosen), 2831)
        self.assertEqual(len(strict(root, "validation")), 1937)
        self.assertFalse({x.group for x in a + d} & {x.group for x in chosen})
        self.assertEqual(len(set(sample(root)) & set(chosen)), 512)


@unittest.skipUnless(os.getenv("NERVA_LAB"), "needs fast_memory binary")
class Native(unittest.TestCase):
    def test_same_prefix_different_later_teacher(self):
        b = Path(os.environ["NERVA_LAB"])
        cue = [[0], [22]]

        def lesson(t):
            return dict(
                op="stream",
                state=dict(rows=[[[0, 1.0]]], outputs=3),
                plans=[plan("selective", 1)],
                phases=[dict(lessons=[[cue, t]], probes=[cue])],
            )

        responses = call(b, "allocate", [lesson(1), lesson(2)])
        x, y = [r[0]["frames"][0] for r in responses]
        self.assertEqual(x["before"], y["before"])
        self.assertNotEqual(x["probes"], y["probes"])

    @unittest.skipUnless(os.getenv("NERVA_INTENT"), "needs saved intent model")
    def test_paired_rails(self):
        model = read(Path(os.environ["NERVA_INTENT"]))
        self.assertEqual(model["state"]["outputs"], 60)
        self.assertEqual(len(model["vocabulary"]), 59978)
        self.assertEqual(sum(map(len, model["state"]["rows"])), 642515)


@unittest.skipUnless(os.getenv("NERVA_ASK"), "needs installed launcher")
class Demo(unittest.TestCase):
    def invoke(self, *args, ok=True):
        p = subprocess.run(
            [os.environ["NERVA_ASK"], "--json", *args], capture_output=True, encoding="utf-8"
        )
        self.assertEqual(p.returncode == 0, ok, p.stderr[:200])
        if ok:
            return json.loads(p.stdout)

    def test_cli(self):
        self.assertEqual(set(self.invoke("--liste")), set(TITLES))
        self.invoke("--lernen", "alarm_set", "Termin", ok=False)
        self.invoke("--speicher", "/", "--lernen", "abc", "Wie spät", ok=False)
        self.invoke("--lernen", "alarm_set", ok=False)
        self.invoke("!!!", ok=False)

    def test_reload_and_release(self):
        with tempfile.TemporaryDirectory() as path:
            d = Path(path) / "private"
            q = "Merke dir bitte meinen Lindentag"
            other = "Wie wird das Wetter morgen in Berlin?"
            t = self.invoke(q)
            self.assertIsNotNone(t["code"])
            before = self.invoke(other)["code"]
            self.assertEqual(before, "weather_query")
            teacher = "calendar_set" if t["code"] != "calendar_set" else "alarm_set"
            args = ["--speicher", str(d)]
            r = self.invoke(*args, "--lernen", teacher, q)
            self.assertEqual((r["before"], r["code"], r["used"]), (t["code"], teacher, 1))
            p = d / "kontakte.json"
            content = p.read_bytes()
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            self.assertNotIn(b"lindentag", content.lower())
            after = self.invoke(*args, q.upper() + "!")
            self.assertEqual(
                (after["code"], after["source"], after["executed"]), (teacher, "Speicher", False)
            )
            self.assertEqual(self.invoke(*args, other)["code"], before)
            self.assertEqual(p.read_bytes(), content)
            self.assertEqual(self.invoke(q)["code"], t["code"])
            end = self.invoke(*args, "--lernen", t["code"], q)
            self.assertEqual((end["used"], end["released"]), (0, 1))
            self.assertEqual(self.invoke(*args, q)["code"], t["code"])
            p.write_bytes(b"{}")
            self.invoke(*args, "--lernen", teacher, q, ok=False)
            self.assertEqual(p.read_bytes(), b"{}")


if __name__ == "__main__":
    unittest.main()
