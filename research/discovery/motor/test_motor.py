from copy import deepcopy
import csv
from pathlib import Path
import subprocess
import sys
import unittest

from ..cycles import world
from ..cycles.evaluate import read_frozen
from ..cycles.operations import Operations
from ..cycles.protocol import BACKEND, ROWS, cues, endpoint, reload
from . import act, analyze, recur, verify
from .export import emit
from .sweep import LEVELS, SEEDS
from .world import draw, canonical

ROOT = Path(__file__).parent


def read(group, arm):
    return read_frozen(ROOT / "recurrent" / group / (arm + ".jsonl"))[1]


class Motor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ops = Operations()

    def test_online_process_has_no_solver_or_world(self):
        imports = subprocess.check_output(
            [sys.executable, "-c", "import discovery.motor.recur, sys; print(*sys.modules)"],
            text=True).split()
        actual = {name for name in imports if name.startswith("discovery.")}
        self.assertEqual(actual, {"discovery.motor", "discovery.motor.act", "discovery.motor.recur",
                                  "discovery.cycles", "discovery.cycles.protocol"})

    def test_no_rotated_duplicates(self):
        old = {canonical(t) for seed in (world.PLAN, world.REPLICATION) for t in world.machines(seed)}
        fresh = [canonical(t) for batch in (draw(), draw(True), analyze.unseen()) for t in batch]
        self.assertEqual(len(fresh), 90)
        self.assertEqual(len(set(fresh) - old), 90)

    def test_forecast_memory_exhaustive(self):
        with endpoint([act.MOTOR]) as neurons:
            _, table = act.load_projection(ROOT / "frozen/projection.json", neurons)
        self.assertEqual(len(table), 16)
        for s in range(16):
            for x in range(6):
                self.assertEqual(table[s][x], list(self.ops.predict(s, x)))
                self.assertLessEqual(len(set(table[s][x])), 6)
        self.assertEqual(len(set(table[2][3])), 6)

    def test_plateau_example_and_weight_only_recall(self):
        index = 14
        old = read_frozen(ROOT / "frozen/motor8.jsonl")[1][index]
        self.assertIsNone(old["word"])
        target = draw()[index]
        queries = []
        def measure(xs):
            queries.append(list(xs))
            return world.endpoint(target, xs)
        with endpoint([act.MOTOR]) as neurons, endpoint([BACKEND]) as circuit:
            _, table = act.load_projection(ROOT / "frozen/projection.json", neurons)
            result = recur.learn(index, 8, True, measure, circuit, neurons, table)
        self.assertEqual(result, read("original", "loop8")[index])
        self.assertEqual(len(queries), 10)
        self.assertEqual(queries[5], [0, 0, 0, 4])
        self.assertEqual(result["word"], [2, 2, 4, 7, 6])
        with endpoint([act.MOTOR]) as neurons, endpoint([BACKEND]) as circuit:
            _, spikes = circuit(dict(weights=reload(result["memory"]), frozen=True, cues=cues()))
            recalled = act.decode(neurons(dict(request="support", spikes=spikes)))
        self.assertEqual(recalled, ("agreement", result["word"]))

    def test_incomplete_knowledge_blocks_emission(self):
        self.assertEqual(act.decode(dict(periods=[], rows=[[]] * ROWS)), ("inconsistent", None))
        alternatives = [[0] for _ in range(ROWS)]
        alternatives[-1].append(6)
        self.assertEqual(act.decode(dict(periods=[1, 6], rows=alternatives)), ("open", None))

    def test_reject_corrupt_state_time_and_sensor(self):
        source = read("original", "loop8")[0]
        with endpoint([act.MOTOR]) as neurons, endpoint([BACKEND]) as circuit:
            for field, reason in [(3, "latency"), (5, "spike count"), (2, "observed endpoint")]:
                damaged = deepcopy(source)
                damaged["probes"][0][field] += 1
                with self.assertRaisesRegex(ValueError, reason):
                    verify.audit(damaged, draw()[0], 8, True, neurons, circuit, self.ops)
            damaged = deepcopy(source)
            damaged["probes"][0][4][0] ^= 1
            with self.assertRaisesRegex(ValueError, "reachability"):
                verify.audit(damaged, draw()[0], 8, True, neurons, circuit, self.ops)

    def test_feedback_cut_and_latency_ceiling(self):
        for group in recur.GROUPS:
            self.assertTrue(all(r["word"] is None and r["stop"] == "silent" for r in read(group, "cut")))
        for seed in SEEDS:
            six = [analyze.normalized(r, 6) for r in analyze.records(ROOT, seed, 6)]
            for level in (7, 8):
                self.assertEqual([analyze.normalized(r, level)
                                  for r in analyze.records(ROOT, seed, level)], six)

    def test_costs_include_endpoints_only(self):
        for seed in SEEDS:
            with (ROOT / "capacity" / str(seed) / "summary.csv").open() as f:
                results = list(csv.DictReader(f))
            for level, row in zip(LEVELS, results, strict=True):
                records = analyze.records(ROOT, seed, level)
                costs = [sum(probe[2] is not None for probe in r["probes"]) for r in records]
                self.assertEqual(int(row["measurements"]), sum(costs))
                for budget in analyze.BUDGETS:
                    self.assertEqual(int(row[f"at_{budget}"]),
                                     sum(n <= budget for n in costs))
        self.assertIn("def sweep : List Row", emit(ROOT))


if __name__ == "__main__":
    unittest.main()
