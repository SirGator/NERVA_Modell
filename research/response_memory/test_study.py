"""Exercise isolation, exact coverage, counterexamples and the local interface."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from .ask import structured, store
from .assessment import emitted, overlap
from .audit import rotate
from .corpus import frame, locate, parse_sgd, schema, target
from .cycle import grade
from .lesson import apply, lesson, teaching
from .order import display, structure, teach
from .phrases import learn, Speaker
from .reference import select
from .surface import counts
from .verify import scaled
from .writer import concept, decide


def lab(a="Kiel", b="ready"):
    return frame("sgd", "Lab_1", [], [("inform.station", a), ("inform.state", b)])


class Study(unittest.TestCase):
    def test_excluded_actions(self):
        for k, vs in (("x", ["False"]), ("x", ["TRUE"]), ("intent", ["Foo"]), ("x", [])):
            self.assertIsNone(parse_sgd(dict(service="lab", da=[(4, k, vs)])))
        f = parse_sgd(dict(service="lab", da=[(4, "city", ["x"]), (10, "", [])]))
        self.assertEqual(f["actions"], ["notify_success"])
        self.assertEqual(f["slots"], [["inform.city", "x"]])

    def test_aliases_and_duplicates(self):
        f = frame("de", "mtop", ["A"], [("x", "z"), ("x", "Z"), ("x", "b")])
        self.assertEqual(f["slots"], [["x", "b"], ["x", "Z"], ["x", "z"]])
        self.assertEqual(schema(f), (("A", 0), ("x", 3)))
        self.assertNotEqual(concept(f), concept(dict(f, slots=f["slots"][:2])))
        self.assertEqual(structure(lab()), structure(lab("Bonn", "offline")))

    def test_one_span_per_address(self):
        self.assertIsNone(locate("Kiel", ["Kiel", "Kiel"]))
        m = locate("York and New York", ["New York", "York"])
        self.assertEqual(m, [[0, 4, 1], [9, 17, 0]])
        self.assertEqual(target("York and New York", m)["pieces"], ["", " and ", ""])
        self.assertFalse(overlap("KIEl", ["Kiel"]))
        self.assertTrue(overlap("Kiel / Kiel", ["Kiel", "Kiel"]))

    def test_form_transfer(self):
        item = lab()
        t = target("Kiel is ready.", locate("Kiel is ready.", [v for _, v in item["slots"]]))
        bank = learn([dict(frame=item, teacher=t)])
        self.assertNotIn("Kiel", str(bank))
        speaker = Speaker(bank)
        for k in ("whole", "pieces", "hybrid"):
            y = speaker.say(lab("Bonn", "closed"), [1, 0], k)
            self.assertEqual(y["text"], "Bonn is closed.")
            self.assertTrue(emitted(y, lab("Bonn", "closed"), [1, 0]))
        self.assertEqual(
            speaker.say(dict(item, actions=["notify_failure"]), [1, 0], "hybrid")["text"], ""
        )

    def test_masked_sample(self):
        old = lab()
        new = dict(old, actions=["request.time"])
        examples = [
            dict(frame=f, key=str(i), group=str(i // 2))
            for i, f in enumerate([old] * 96 + [new] * 96)
        ]
        selected = select([dict(frame=old)], examples)
        self.assertEqual([x["known"] for x in selected], [True] * 48 + [False] * 48)
        self.assertEqual(len({int(x["key"]) // 2 for x in selected}), 96)
        self.assertEqual(select([dict(frame=old)], examples[::-1]), selected)
        self.assertEqual(teaching(examples[0]["group"]), teaching(examples[1]["group"]))

    def test_wrong_roles_keep_values(self):
        record = lesson(lab(), "Kiel is ready.")
        wrong = apply(lab(), dict(record, order=rotate(record["order"])))
        self.assertEqual(wrong["text"], "ready is Kiel.")
        self.assertTrue(overlap(wrong["text"], ["Kiel", "ready"]))
        with self.assertRaises(ValueError):
            emitted(wrong, lab(), record["order"])
        with self.assertRaises(ValueError):
            apply(lab(), dict(record, order=[0, 0]))

    def test_phrase_can_repeat_a_value(self):
        f = frame("en", "mtop", ["X"], [("a", "How many")])
        text = "how many How many"
        required, free = counts(text, f, [[0, 9, 17]])
        self.assertEqual(free["how many"], 1)
        self.assertEqual(required["how many"], 1)
        self.assertEqual(counts(text, f)[1]["how many"], 2)

    def test_separate_course(self):
        self.assertIsNone(lesson(lab(), "Kiel"))
        self.assertIsNone(lesson(lab(), "Kiel is ready at 10."))
        rec = lesson(lab(), "Kiel is ready.")
        self.assertEqual(apply(lab("Bonn", "offline"), rec)["text"], "Bonn is offline.")
        with self.assertRaises(ValueError):
            apply(dict(lab(), service="Lab_2"), rec)

    def test_new_file_only(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "phrase.json"
            with self.assertRaises(ValueError):
                store("Kiel is ready for Kiel", lab(), p)
            self.assertFalse(p.exists())
            store("Kiel is ready.", lab(), p)
            self.assertNotIn("Kiel", p.read_text())
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(FileExistsError):
                store("Kiel is ready.", lab(), p)

    def test_first_consistent_variant(self):
        f = lab()
        options = [dict(text=t) for t in ("a", "b", "c")]
        n = decide(options, f, {"a": lab("Bonn"), "b": f, "c": f})
        self.assertEqual(n, 1)
        result = grade([dict(frame=f, options=options, selected=n)], [lab("Bonn")])
        self.assertEqual(result["first"]["accidental"], 1)
        self.assertEqual(result["selected"]["false_agreement"], 1)
        self.assertEqual(result["selected"]["correct"], 0)
        self.assertEqual(decide([dict(text=""), dict(text="a")], f, {}), 0)

    def test_bad_arguments(self):
        for fields in ([], ["notify_success"], ["a="], ["a=ok"] * 10, ["a=ok\x00"]):
            with self.assertRaises(ValueError):
                structured("de", "Lab_1", None, fields)
        f = structured("de", "Lab_1", None, ["notify_success", "inform.name=a=b"])
        self.assertEqual(f["actions"], ["notify_success"])
        self.assertEqual(f["slots"], [["inform.name", "a=b"]])

    def test_float_export(self):
        self.assertEqual(scaled(2**-149), 1)
        self.assertEqual(scaled(-0.5), -(1 << 148))
        with self.assertRaises(ValueError):
            scaled(0.1)


@unittest.skipUnless(os.getenv("NERVA_LAB"), "Rust example required")
class Native(unittest.TestCase):
    def test_predecessor_and_static(self):
        f = lab()
        examples = [dict(frame=f, teacher=dict(order=[1, 0]), key="x")]
        binary = Path(os.environ["NERVA_LAB"])
        for mode in ("static", "history"):
            net = teach(binary, examples, mode)
            fs = [
                f,
                lab("Bonn"),
                dict(f, slots=[]),
                dict(f, slots=f["slots"][:1]),
                frame("sgd", "Out_1", [], [("inform.test", str(i)) for i in range(9)]),
            ]
            paths, details = display(binary, net, fs)
            self.assertEqual(len(details["shapes"]), 4)
            self.assertEqual(paths[0]["long"], [1, 0])
            self.assertEqual(paths[0], paths[1])
            for plan, item in zip(paths, fs, strict=True):
                self.assertEqual(plan["long"], plan["mask"])
                self.assertEqual(sorted(plan["long"]), list(range(len(item["slots"]))))


@unittest.skipUnless(
    os.getenv("NERVA_WRITER") and os.getenv("NERVA_CONTINUAL"), "trained models required"
)
class Interface(unittest.TestCase):
    def invoke(self, *args):
        return json.loads(
            subprocess.check_output(
                [sys.executable, "-B", "-m", "response_memory.ask", "--json", *args]
            )
        )

    def test_local(self):
        q = self.invoke("--ruecklesen", "Wie ist das Wetter morgen in Bremen")
        self.assertEqual(q["frame"]["actions"], ["GET_WEATHER"])
        self.assertTrue(q["answer"]["match"])
        self.assertIn("Bremen", q["answer"]["text"])

    def test_reply(self):
        q = self.invoke("--dienst", "Hotels_4", "--feld", "inform.price_per_night=$420")
        self.assertIn("$420", q["answer"]["text"])

    def test_teaching(self):
        def task(a, b):
            return [
                "--dienst",
                "Lab_1",
                "--feld",
                "inform.state=" + b,
                "--feld",
                "inform.station=" + a,
            ]

        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "example.json"
            self.invoke(*task("Kiel", "ready"), "--beispiel", "Kiel is ready.", "--speichern", p)
            self.assertFalse(self.invoke(*task("Bonn", "offline"))["answer"]["text"])
            self.assertEqual(
                self.invoke(*task("Bonn", "offline"), "--gelernt", p)["answer"]["text"],
                "Bonn is offline.",
            )


if __name__ == "__main__":
    unittest.main()
