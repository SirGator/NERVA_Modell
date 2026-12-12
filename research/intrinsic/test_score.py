from hashlib import sha256
import json
from pathlib import Path
import random
import tempfile
import unittest

from . import score


def fixture():
    plan = [(arm, seed, n, k) for arm in ("frozen", "pair", "rate", "hippo", "random")
            for seed in (71, 73) for n in ((0,) if arm == "random" else (128, 256)) for k in "ad"]
    random.Random(1903).shuffle(plan)
    rows = []
    for trial, (arm, seed, cells, cycle) in enumerate(plan):
        for slot in range(64):
            key = cycle if slot < 32 else {"a": "d", "d": "a"}[cycle]
            if arm == "random":
                key = "ad"[slot % 2]
            motor = None if arm == "random" else [int(key == "a"), int(key == "d")]
            rows.append(dict(i=len(rows), trial=trial, slot=slot, arm=arm, seed=seed, cells=cells,
                             cycle=cycle, sent=[key], motor=motor))
    return rows, plan


def path(keys, motor=None):
    return [dict(sent=[] if k == "-" else [k], motor=motor) for k in keys]


class PatternScoreTest(unittest.TestCase):
    def test_paired_assignments_and_two_halves(self):
        rows, plan = fixture()
        report = score.evaluate(rows)
        self.assertEqual(len(report["pairs"]), 18)
        self.assertEqual(len(report["groups"]), 9)
        for item in report["pairs"]:
            self.assertEqual([plan[i][-1] for i in item["trials"]], ["a", "d"])
            self.assertEqual(item["all"]["a_effect"], 0)
            self.assertEqual(item["all"]["preference_sum"], 0)
            self.assertEqual(item["all"]["slots"], 128)
            if item["arm"] == "random":
                self.assertIsNone(item["first"]["motor"])
                self.assertIsNone(item["all"]["cycle_a"]["motor"])
                self.assertEqual(item["first"]["different_actions"], 0)
            else:
                self.assertEqual(item["first"]["a_effect"], 1)
                self.assertEqual(item["second"]["preference"], -1)
                self.assertEqual(item["preference_change"], -2)
                self.assertEqual(item["traces"][0], "a"*32+"d"*32)
                self.assertEqual(item["all"]["motor"]["different_slots"], 64)
                self.assertEqual(item["all"]["motor"]["l1"], 128)
                self.assertEqual(item["all"]["cycle_a"]["switches"], 1)
                self.assertEqual(item["first"]["cycle_a"]["switches"], 0)
        for group in report["groups"]:
            self.assertEqual(group["all"]["slots_per_assignment"], 128)
            self.assertEqual(group["all"]["cycle_a"]["switches"], 126 if group["arm"] == "random" else 2)
            self.assertEqual(group["first"]["cycle_d"]["longest"], 1 if group["arm"] == "random" else 32)

    def test_strict_primary_needs_both_seeds_and_sizes(self):
        rows, _ = fixture()
        for r in rows:
            if r["arm"] == "rate":
                r["sent"] = [r["cycle"]]
                r["motor"] = [1, 1]
        result = score.evaluate(rows)["primary"]
        self.assertTrue(result["rate"]["consistent"])
        self.assertFalse(result["pair"]["consistent"])
        for r in rows:
            if (r["arm"], r["seed"], r["cells"]) == ("frozen", 73, 128):
                r["sent"] = [r["cycle"]]
                r["motor"] = [1, 1]
        result = score.evaluate(rows)["primary"]["rate"]
        self.assertFalse(result["consistent"])
        self.assertEqual(sum(r["positive_and_above_frozen"] for r in result["comparisons"]), 3)

    def test_unequal_silence_changes_estimands(self):
        r = score.period([(path("aa--"), path("add-"))], slice(None))
        self.assertEqual(r["a_effect"], 1/4)
        self.assertEqual(r["preference"], 3/8)
        self.assertEqual(r["preference_sum"], 3)
        self.assertEqual(r["cycle_a"]["silent"], 2)
        self.assertEqual(r["cycle_d"]["silent"], 1)
        self.assertEqual(r["different_actions"], 2)
        r = score.period([(path("----"), path("----"))], slice(None))
        self.assertEqual(r["preference"], 0)
        self.assertEqual(r["cycle_a"]["longest"], 0)

    def test_strong_side_bias_alone_has_zero_paired_preference(self):
        r = score.period([(path("aaaa"), path("aaaa"))], slice(None))
        self.assertEqual((r["a_effect"], r["preference"]), (0, 0))
        self.assertEqual(r["cycle_presses"], r["random_presses"])

    def test_times_and_counts_are_distinct(self):
        a = path("aa-a-d", [3, 3])
        d = path("ad-a-d", [3, 3])
        d[0]["motor"] = [4, 2]
        a[2]["motor"] = d[2]["motor"] = [0, 0]
        r = score.period([(a, d)], slice(None))
        self.assertEqual(r["motor"], dict(different_slots=1, same_counts_different_choice=1,
                                          different_counts_same_choice=1, l1=2))
        side = r["cycle_a"]
        self.assertEqual((side["longest"], side["longest_consecutive"]), (3, 2))
        self.assertEqual((side["switches"], side["adjacent_switches"]), (1, 0))
        self.assertEqual(side["motor"], dict(a=15, d=15, no_impulses=1, positive_ties=5, silent_positive_ties=1))

    def test_incomplete_duplicate_or_invalid_records(self):
        rows, _ = fixture()
        with self.assertRaisesRegex(ValueError, "complete trials"):
            score.evaluate(rows[:-1])
        for field, value in (("slot", 3), ("cycle", "x"), ("trial", 10), ("sent", ["a", "d"]),
                             ("motor", [-1, 0]), ("cells", 128.0), ("seed", 72)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                score.evaluate(rows[:1]+[dict(rows[1], **{field: value})]+rows[2:])
        for r in rows[64:128]:
            r.update({k: rows[0][k] for k in ("arm", "cells", "seed", "cycle")})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            score.evaluate(rows)

    def test_folder_hash_and_plan(self):
        rows, plan = fixture()
        with tempfile.TemporaryDirectory() as work:
            p = Path(work)
            raw = "".join(json.dumps(r)+"\n" for r in rows).encode()
            (p/"journal.jsonl").write_bytes(raw)
            meta = dict(completed=True, plan=plan, protocol="I01", steps=64,
                        hashes={"journal.jsonl": sha256(raw).hexdigest()})
            (p/"meta.json").write_text(json.dumps(meta))
            self.assertEqual(score.audit(p)["rows"], 2304)
            (p/"meta.json").write_text(json.dumps(dict(meta, plan=plan[::-1])))
            with self.assertRaisesRegex(ValueError, "plan"):
                score.audit(p)
            (p/"journal.jsonl").write_bytes(raw+b" ")
            with self.assertRaisesRegex(ValueError, "changed"):
                score.audit(p)
