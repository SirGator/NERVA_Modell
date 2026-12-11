import copy
import csv
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import assess, challenge, evaluate, world
from .operations import NAMES, Operations
from .protocol import BACKEND, ROWS, cues, decode, endpoint, pack, reload, store, unpack

ROOT = Path(__file__).parent


class Cycles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ops = Operations()
        cls.samples = list(assess.batches(ROOT, cls.ops))

    def test_instrument_and_recalled_primitives(self):
        for state, x in product(range(16), repeat=2):
            self.assertEqual(self.ops.predict(state, x),
                             tuple(world.step(op, state, x) for op in world.STATIONS))
        with self.assertRaises(ValueError):
            world.endpoint(("hold",), [16])
        with self.assertRaises(ValueError):
            pack([-1])
        self.assertEqual(unpack(pack(list(range(16)))), list(range(16)))

    def test_spike_pools_are_not_resolved_by_guessing(self):
        all_ops = list(range(len(NAMES)))
        spikes = [all_ops] * len(cues())
        self.assertIsNone(decode(spikes))
        self.assertEqual(challenge.count(challenge.families(spikes)), sum(8**i for i in range(1, 7)))
        spikes[:3] = [[], [3], [0]]
        self.assertEqual(decode(spikes), [3, 0])
        with self.assertRaises(ValueError):
            challenge.families(spikes[:-1])

    def test_search_distinguishes_the_clock_from_the_count(self):
        options = {1: [[0]], 6: [[0]] * 5 + [[1]]}
        (xs, prior), _ = challenge.question(options, self.ops, 2)
        self.assertEqual((len(xs), prior), (6, 2))
        self.assertNotEqual(xs[-1], 2)
        self.assertIsNone(challenge.question({1: [[0]], 3: [[0]] * 3}, self.ops, 2, full=True)[0])

    def test_unobservable_disagreement_causes_abstention(self):
        class Aliases:
            def predict(self, state, x):
                return (state,) * 7 + (state if x <= 5 else state + 1,)
        calls = []
        with endpoint([BACKEND]) as circuit:
            result = challenge.learn(lambda xs: calls.append(xs) or 2, circuit, Aliases())
        self.assertEqual(calls, [[]])
        self.assertEqual((result["stop"], result["word"]), ("ambiguous", None))

    def test_incompatible_observation_does_not_produce_a_program(self):
        with endpoint([BACKEND]) as circuit:
            result = challenge.learn(lambda xs: 14 if xs else 2, circuit, self.ops)
        self.assertEqual(result["stop"], "inconsistent")
        self.assertIsNone(result["word"])

    def test_exhaustive_behavior_and_shortest_witness(self):
        self.assertEqual(evaluate.compare(("hold",), [0, 0], self.ops)["status"], "equivalent")
        _, _, target, _, prior = self.samples[24]
        word = prior["programs"][0]
        self.assertEqual(word, [1, 6])
        witness = evaluate.compare(target, word, self.ops)
        self.assertEqual(witness["witness"], "0010")
        for size in range(4):
            for xs in product(range(16), repeat=size):
                state = 2
                for i, x in enumerate(xs):
                    state = self.ops.predict(state, x)[word[i % len(word)]]
                self.assertEqual(state, world.endpoint(target, xs))

    def test_revision_and_recall_after_process_restart(self):
        _, _, target, data, _ = self.samples[24]
        requested = []
        def measure(xs):
            requested.append(list(xs))
            return world.endpoint(target, xs)
        with endpoint([BACKEND]) as circuit:
            actual = challenge.learn(measure, circuit, self.ops)
        self.assertEqual(actual, data)
        self.assertEqual(len(requested), 1 + len(data["trace"]))
        self.assertEqual(requested[7], [0, 0, 3, 2])
        self.assertEqual(data["trace"][6][2:7], [2, 586, "16", 3, "16"])
        self.assertEqual(data["word"], [1, 6, 1, 1])
        self.assertEqual(store(reload(data["memory"])), data["memory"])
        with endpoint([BACKEND]) as circuit:
            metrics = assess.replay(circuit, self.ops, data, target)
            self.assertEqual(metrics["symbols"], sum(map(len, requested)))
            damaged = copy.deepcopy(data)
            damaged["trace"][6][1] += 1
            with self.assertRaisesRegex(ValueError, "state or size mismatch"):
                assess.replay(circuit, self.ops, damaged, target)

    def test_cohorts_and_measurement_accounting(self):
        with (ROOT / "challenges/outcomes.csv").open() as f:
            outcomes = list(csv.DictReader(f))
        self.assertEqual(len(outcomes), 60)
        sets = {}
        for (batch, i, target, data, _), row in zip(self.samples, outcomes, strict=True):
            sets.setdefault(batch, set()).add(target)
            self.assertEqual((row["batch"], int(row["id"])), (batch, i))
            self.assertEqual(int(row["symbols"]), sum(len(t[0]) for t in data["trace"]))
            self.assertEqual(int(row["measurements"]), len(data["trace"]))
            self.assertTrue(all(0 < len(t[0]) <= ROWS and max(unpack(t[0])) <= 5 for t in data["trace"]))
            self.assertEqual(evaluate.compare(target, data["word"], self.ops)["status"], "equivalent")
        self.assertEqual(len(sets["replication"] - sets["original"]), 26)
        with (ROOT / "challenges/budgets.csv").open() as f:
            for row in csv.DictReader(f):
                n = int(row["budget"])
                batch = [d for b, _, _, d, _ in self.samples if b == row["batch"]]
                self.assertEqual(int(row["symbols"]), sum(len(t[0]) for d in batch for t in d["trace"][:n]))
                self.assertEqual(int(row["solved"]), sum(len(d["trace"]) <= n for d in batch))

    def test_modified_run_is_rejected(self):
        with TemporaryDirectory() as output:
            copy_path = Path(output) / "trials.jsonl"
            for name in ("SHA256SUMS", copy_path.name):
                (copy_path.parent / name).write_bytes((ROOT / "results" / name).read_bytes())
            with copy_path.open("a") as out:
                out.write(" ")
            with self.assertRaisesRegex(ValueError, "checksum"):
                evaluate.load_trials(copy_path, self.ops)


if __name__ == "__main__":
    unittest.main()
