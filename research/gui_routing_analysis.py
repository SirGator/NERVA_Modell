"""Audit the pre-defined gui_routing experiment and aggregate paired trials."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

from contingency_eligibility_analysis import source_record

ARMS = ("core_only", "distributed", "distributed_frozen")
DOSES = (0, 4, 16)
SEEDS = range(615001, 615017)


def measure(probes):
    starts = defaultdict(list)
    result = Counter()
    for p in probes:
        x, target = p["start"], p["target"]
        keys = p["keys"]
        assert 1 <= len(keys) <= 12
        correct = keys[0] == ("a" if target < x else "d")
        starts[x, abs(target - x)].append(correct)
        result["first_correct"] += correct
        result["first_idle"] += keys[0] is None
        for key in keys:
            assert x != target
            x = max(0, min(6, x + {"a": -1, "d": 1, None: 0}[key]))
        assert (x == target) == p["success"]
        assert p["success"] or len(keys) == 12
        result["successes"] += p["success"]
    assert len(starts) == 4 and all(len(pair) == 2 for pair in starts.values())
    result["both_correct"] = sum(map(all, starts.values()))
    return result


def audit(root):
    totals = defaultdict(Counter)
    seen, inputs = set(), {}
    for path in sorted((root / "records").glob("*.json")):
        record, _ = source_record(path.read_bytes())
        assert record["full_replay_checked"]
        config = record["job"]["effective_config"]
        arm, dose, seed = (config[k] for k in ("arm", "train_episodes", "seed"))
        assert (arm, dose, seed) not in seen
        seen.add((arm, dose, seed))
        probes = record["details"]["probes"]
        scenes = {(p["start"], p["target"]) for p in probes}
        assert len(scenes) == 8
        for p in probes:
            x, goal = p["start"], p["target"]
            assert (x, x + x - goal) in scenes
            fingerprint = p["first_window"]["input_fingerprint"]
            assert inputs.setdefault((seed, dose, x, goal), fingerprint) == fingerprint
        stats = measure(probes)
        assert all(record["metrics"][k] == v for k, v in stats.items())
        totals[arm, dose].update(stats)
    assert seen == {(a, d, s) for a in ARMS for d in DOSES for s in SEEDS}
    assert len(inputs) == len(SEEDS) * len(DOSES) * 8
    return totals


if __name__ == "__main__":
    data = audit(Path(sys.argv[1]))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    fields = ("successes", "first_correct", "first_idle", "both_correct")
    writer.writerow(["arm", "episodes", "probes", "pairs", *fields])
    for arm in ARMS:
        for dose in DOSES:
            writer.writerow([arm, dose, len(SEEDS) * 8, len(SEEDS) * 4,
                             *(data[arm, dose][key] for key in fields)])
