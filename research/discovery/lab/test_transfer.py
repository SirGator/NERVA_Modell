import json
from pathlib import Path
import tempfile
import unittest

from ..engine import Inconclusive, digest
from . import combine, conjectures, controls, relations, session, transfer
from .export import emit
from .snapshot import Snapshot

HERE = Path(__file__).parent
DATA = HERE / "frozen"


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = Snapshot(DATA)

    def test_from_scratch(self):
        def check(name, data):
            self.assertEqual(digest(data), digest(json.loads((DATA / name).read_text())))
        initial = session.seed()
        check("initial.json", initial)
        revised = session.resume(json.loads(json.dumps(initial)))
        check("revised.json", revised)
        revised = json.loads(json.dumps(revised))
        check("extension.json", combine.extend(revised))
        check("law.json", conjectures.propose(revised))

    def test_no_trivial_implications(self):
        self.assertEqual(len(self.snapshot.rules), 6)
        for body, head in self.snapshot.rules:
            self.assertNotIn(head, body)
            self.assertEqual(len(body), 2)
            contexts = relations.observe()
            self.assertTrue(any(set(body) <= set(facts) for facts in contexts))
            for premise in body:
                self.assertTrue(any(premise in facts and head not in facts for facts in contexts))
        # A symmetric measurement needs only one premise. Completely absent
        # relations in this population must not yield vacuous conditional laws.
        same = relations.induce(relations.observe(set.__eq__))
        for body, (a, b) in relations.rules(same):
            self.assertEqual(body, ((b, a),))
        with self.assertRaises(Inconclusive):
            relations.induce(relations.observe(set.isdisjoint))

    def test_blind_transfer(self):
        scores = transfer.evaluate(self.snapshot)
        self.assertEqual(scores, json.loads((HERE / "scores.json").read_text()))
        self.assertEqual(scores.pop("example"), 12)
        scores.pop("fingerprint")
        for task, count in dict(grid=1008, steps=1008, highest=512, lowest=512,
                                graph_closure=4096, stacks=512, equations=24192).items():
            self.assertEqual(scores[task], {"correct": count, "total": count})

    def test_removing_each_primitive(self):
        results = controls.ablate(self.snapshot)
        self.assertEqual(digest(results), digest(json.loads((HERE / "controls.json").read_text())))
        for key in ("grid", "steps", "ruler"):
            self.assertIsNone(results[key]["program"])
        self.assertEqual(results["inverted"]["program"], self.snapshot.program)

    def test_manifest_guard_and_export(self):
        with tempfile.TemporaryDirectory() as folder:
            for file in DATA.iterdir():
                if file.is_file():
                    (Path(folder) / file.name).write_bytes(file.read_bytes())
            with (Path(folder) / "law.json").open("a") as out:
                out.write(" ")
            with self.assertRaises(ValueError):
                Snapshot(folder)
        self.assertIn(self.snapshot.fingerprint, emit(self.snapshot))
        self.assertIn("def identities", emit(self.snapshot))
