"""Protocol controls and full local dialogue through separate processes."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from allocation.corpus import Utterance, draw
from capability_lab.choice import call
from capability_lab.experiment import read
from .alignment import shifted, nearest, learn, score
from .assessment import measure, audit
from .context import channels, SIDE, cue, route, project, restricted, ask, resolve
from .context_eval import ceiling
from .capacity import bound, observations, sweep
from .origin import exact
from .dispatch import arrange
from .policy import choose, mix, assignments, threshold
from .sources import Source, align, assignment, view
from .train import check_state


def values(i):
    return [float(j == i) for j in range(60)]


class Protocol(unittest.TestCase):
    def test_check_actual_original(self):
        examples = {("the weather", "das wetter"): {"the weather"}}
        self.assertTrue(exact(examples, "the weather", "Das Wetter?"))
        examples[("the weather", "das wetter")].add("traffic")
        self.assertFalse(exact(examples, "the weather", "Das Wetter?"))
        self.assertFalse(exact(examples, "the weather", "Verkehr"))

    def test_capacity_and_information(self):
        examples = [("Bitte", "morgen", 1), ("BITTE", "heute", 0), ("Bitte", "morgen", 1)]
        labels = [1, 0, 1]
        for mode, weights in [("first", [2]), ("copy", [2]), ("pair", [2, 1])]:
            self.assertEqual(bound(observations(examples, mode), labels), weights)

    def test_components(self):
        rows = [Source(str(i), f"en {i}", f"de {i}", (f"tr {i}",)) for i in range(100)]
        rows[0] = Source("0", "en 1", "de 2", ("tr 3", "tr 4"))
        folds = assignment(rows)
        self.assertEqual(len(set(folds[str(i)] for i in range(5))), 1)
        a, b, count = align(rows, {("de", "de 5"), ("en", "en 6"), ("de", "tr 7")})
        self.assertEqual(count["previous"], 3)
        self.assertEqual(count["missing_or_ambiguous"], 1)
        self.assertEqual([x[0] for x in a], [x[0] for x in b])

    def test_seal(self):
        items = [Utterance(str(i), str(i)) for i in range(23)]
        rows = [dict(tie=draw(r.group, 13001), margin=-1) for r in items]
        limit = threshold(rows, "margin")
        sel = assignments(rows, dict(margin=limit))
        self.assertEqual(len(sel["margin-20"]), 4)
        self.assertEqual(sel["margin-online"], sel["margin-20"])
        self.assertEqual(sel["margin-0"], [])
        self.assertEqual(sel["margin-100"], list(range(23)))
        self.assertEqual(shifted(items, 13003), arrange(items))
        self.assertEqual(sorted(arrange(items)), list(range(23)))
        for perm in (arrange(items), nearest(items)):
            self.assertTrue(all(i != j for i, j in enumerate(perm)))

    def test_count(self):
        count, _ = measure([0, 2, None, 3], [2, 1, 1, 1], [0, 1, 1, 1], [0, 1, 2])
        self.assertEqual(
            [count[k] for k in ("gain", "loss", "unasked_errors", "correct")], [2, 1, 1, 2]
        )
        with self.assertRaises(ValueError):
            measure([0], [1], [1], [0, 0])
        self.assertEqual(ceiling(["x", "x", "x", "y"], [1, 1, 2, 2]), 3)

    def test_roles(self):
        self.assertEqual(channels("Grüße, ÖL!"), channels("grüsse o\u0308l"))
        self.assertNotEqual(channels("A B"), channels("B A"))
        self.assertTrue(max(channels("a")) < SIDE <= min(channels("a", True)))
        with self.assertRaises(ValueError):
            channels("--")
        with self.assertRaises(ValueError):
            channels("a " * 257)

    def test_context_abstention(self):
        gate = dict(chosen="margin", weight=1, limits=dict(margin=dict(level=-0.3, tie="")))
        guard = dict(chosen="cosine", limits=dict(cosine=0.3))
        row = dict(margin=-0.1, tie="")
        self.assertTrue(ask(row, gate, [], None))
        self.assertFalse(ask(row, gate, [1], 0))
        self.assertTrue(ask(row, gate, [1, 2], 0))
        a, b = values(1), values(2)
        self.assertEqual(resolve(a, b, [], gate, guard), (1, "rejected"))
        self.assertEqual(resolve(a, b, [1, 2], gate, guard), (2, "context"))
        self.assertEqual(resolve(a, b, [1, 3], gate, guard), (None, "open"))
        self.assertIsNone(restricted(b, [1, 3]))
        self.assertIsNone(choose(mix(a, b, 1)))
        self.assertIsNone(choose([0] * 60))
        self.assertEqual(resolve(a, a, [], gate, guard), (1, "joined"))

    @unittest.skipUnless(os.getenv("NERVA_DIALOG_STUDY"), "requires study records")
    def test_changing_future_breaks_seal(self):
        folder = Path(os.environ["NERVA_DIALOG_STUDY"])
        early = read(folder / "early/first.json.gz")
        later = read(folder / "later/later.json.gz")
        self.assertEqual(len(audit(folder / "views", early, later)), 2031)
        early["actions"]["margin-20"].pop()
        with self.assertRaises(ValueError):
            audit(folder / "views", early, later)


@unittest.skipUnless(os.getenv("NERVA_LAB"), "requires native executable")
class Native(unittest.TestCase):
    def test_capacity_crossing(self):
        examples = [("Bitte", "Wetter", 1), ("Bitte", "Wecker", 0)]
        first, _ = sweep(self.binary, examples, "first")
        pair, _ = sweep(self.binary, examples, "pair")
        self.assertEqual(first["curve"][256]["random"]["correct"]["high"], 1)
        self.assertEqual(pair["curve"][1]["shortage"], 1)
        self.assertEqual(pair["curve"][2]["random"]["correct"]["low"], 2)

    def setUp(self):
        self.binary = Path(os.environ["NERVA_LAB"])

    def test_opposite_updates(self):
        def teach(t):
            lessons = [[[0, 1], 2, 1, t]]
            job = dict(op="clarify", inputs=3, lessons=lessons, probes=[[0], [2]])
            (r,) = call(self.binary, "allocate", [job])
            self.assertTrue(check_state(3, lessons, r["state"]))
            self.assertEqual(r["currents"][1], [0, 0])
            return r

        a, b = teach(1), teach(2)
        self.assertEqual(a["before"], b["before"])
        self.assertGreater(a["currents"][0][0], 0)
        self.assertLess(b["currents"][0][0], 0)

    def test_binding(self):
        x = [Utterance(str(i), str(i)) for i in range(8)]
        y = [Utterance(str(i), "wort" + str(i)) for i in range(8)]
        net = learn(self.binary, x, y)
        v = [values(i) for i in range(8)]
        out = score(self.binary, net, x, y, v, v, [(0, 0), (0, 1)])
        self.assertGreater(out["bind"][0], out["bind"][1])
        self.assertEqual(out["cosine"], [1, 0])
        self.assertEqual(out["scramble"][0], 0)

    def test_prefix_is_exact(self):
        a, b = channels("a"), channels("b", True)
        stimuli = [
            cue(a, b, 1),
            cue(a, [], 2),
            cue(channels("a neu"), b, 3),
            cue(a, channels("c", True), 2),
        ]
        image, r = route(
            self.binary,
            None,
            [[stimuli[0], 1], [stimuli[1], 6], [stimuli[2], 4], [stimuli[3], 7]],
            stimuli,
        )
        self.assertEqual(project(image, a), [1, 7])
        self.assertEqual(project(image, channels("a neu")), [4])
        self.assertEqual([p["choice"] for p in r["probes"]], [1, 6, 4, 7])
        _, after = route(self.binary, image, [], stimuli)
        self.assertEqual(after["probes"], r["probes"])


@unittest.skipUnless(os.getenv("NERVA_DIALOG_CLI"), "requires installed launcher")
class Application(unittest.TestCase):
    def invoke(self, *args, ok=True):
        reply = subprocess.run(
            [os.environ["NERVA_DIALOG_CLI"], "--json", *args], capture_output=True, encoding="utf-8"
        )
        self.assertEqual(reply.returncode == 0, ok, reply.stderr)
        if ok:
            return json.loads(reply.stdout)

    def test_plain(self):
        self.assertEqual(len(self.invoke("--liste")), 60)
        self.invoke("--lernen", "alarm_set", "Wecker", ok=False)
        self.invoke("--dialog", "Wecker", ok=False)
        self.assertEqual(
            self.invoke("Stell bitte den Wecker für morgen früh um sieben Uhr")["code"], "alarm_set"
        )
        result = self.invoke("Morgen bitte", "--hinweis", "Wie wird das Wetter morgen in Berlin?")
        self.assertEqual(result["source"], "rejected")
        self.assertIsNone(result["code"])
        self.assertEqual(result["hint_alone"], "weather_query")

    def test_two_confirmations(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "persönlich"
            args = ["Morgen bitte", "--speicher", str(d)]
            pair = ["--hinweis", "Wecke mich morgen um sieben"]
            second = ["--hinweis", "Wie wird das Wetter morgen in Berlin?"]
            self.invoke(*args, *pair, "--lernen", "alarm_set")
            r = self.invoke(*args, *second, "--lernen", "weather_query")
            self.assertEqual(r["used"], 2)
            path = d / "kontakte.json"
            original = path.read_bytes()
            self.assertNotIn(b"morgen", original.lower())
            result = self.invoke(*args)
            self.assertEqual(set(result["options"]), {"weather_query", "alarm_set"})
            self.assertTrue(result["requested"])
            self.assertIsNone(result["code"])
            for p, name in ((pair, "alarm_set"), (second, "weather_query")):
                r = self.invoke(*args, *p)
                self.assertEqual((r["source"], r["code"], r["executed"]), ("memory", name, False))
            self.assertIsNone(self.invoke(*args, "--hinweis", "Spiele bitte Radio")["code"])
            self.assertEqual(original, path.read_bytes())
            with path.open("wb") as file:
                file.write(b"{}")
            self.invoke(*args, *pair, "--lernen", "weather_query", ok=False)
            self.assertEqual(path.read_bytes(), b"{}")

    @unittest.skipUnless(os.getenv("NERVA_DIALOG_STUDY"), "requires study records")
    def test_agreement_with_heldout_actions(self):
        folder = Path(os.environ["NERVA_DIALOG_STUDY"])
        doc = read(folder / "context/context.json.gz")["online"]
        a = view(folder / "views", "test", "first")
        b = view(folder / "views", "test", "second")
        row = doc["replies"]["matched"]
        names = read(Path(os.environ["NERVA_INTENT"]))["names"]
        for i in (row["accepted"][0], min(set(doc["selected"]) - set(row["accepted"]))):
            self.assertTrue(self.invoke(a[i].text)["requested"])
            result = self.invoke(a[i].text, "--hinweis", b[i].text)
            j = row["visible"][i]
            self.assertEqual(result["code"], None if j is None else names[j])


if __name__ == "__main__":
    unittest.main()
