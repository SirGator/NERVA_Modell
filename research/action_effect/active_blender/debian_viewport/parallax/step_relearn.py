"""Resume identical native states and replay one physically recorded contingency swap."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import forecast_restart, step_evidence, step_forecast as study

SWAP = {0: 3, 3: 0}


def index(rows):
    groups = defaultdict(dict)
    for row in rows:
        groups[study.pair_key(row)][row["port2"]] = row
    return groups


def alternative(row, groups):
    if row["port2"] not in SWAP:
        return row
    return groups[study.pair_key(row)][SWAP[row["port2"]]]


def staged_experiences(dataset, source):
    groups = index(source)
    acquired = study.training_cases(dataset, source)
    substitutions = {}
    for row in source:
        partner = alternative(row, groups)
        request = study.spec(row, dataset)
        key = runner.digest(request)
        other = study.spec(partner, dataset)
        require(request["a"] == other["a"] and request["b"] == other["b"], "changed acquisition prefix")
        replacement = request | {"c": other["c"]}
        require(key not in substitutions or substitutions[key] == replacement, "inconsistent learned environment")
        substitutions[key] = replacement
    switched = [substitutions[runner.digest(row)] for row in acquired]
    require(len(switched) == len(acquired) and sum(a != b for a, b in zip(acquired, switched, strict=True)) == 48,
            "unequal or empty acquired contingency switch")
    return acquired, switched


def assess(predictions, labels, dataset):
    apertures = study.anchors(labels, dataset)
    original_rows = []
    swapped_rows = []
    groups = index(labels)
    for row, trace in zip(labels, predictions, strict=True):
        aperture = apertures[study.pair_key(row)]
        original_rows.append(row | {"result": study.read(trace["early"], row, dataset, aperture)})
        reached = alternative(row, groups)
        measured = study.read(trace["early"], reached, dataset, aperture)
        swapped_rows.append(reached | {"motor_query": row["port2"], "result": measured})
    old, new = study.pairs(original_rows), study.pairs(swapped_rows)

    def counts(pairs):
        return dict(Counter(pair["direction"] for pair in pairs
                            if pair.get("prefix_exact", True) and pair["verdict"] == "larger"))

    return {"original": {"rows": original_rows, "pairs": old, "correct_by_direction": counts(old)},
            "switched": {"rows": swapped_rows, "pairs": new, "correct_by_direction": counts(new)}}


def experiment(binary, data, checkpoint, expect, folder):
    families = study.prepare(data, allow_observed_prefix_mismatch=True)
    acquisitions, perturbation = staged_experiences(data, families["source"])
    labels = families["heldout"]
    probes = [study.spec(row, data) | {"c": None} for row in labels]
    arms = (("previous", []), ("continued", acquisitions), ("switched", perturbation))

    def run(arm):
        name, training = arm
        flags = ["--resume", checkpoint, "--expect-completed", "96", "--expect-hash", expect]
        if training:
            flags.extend(("--checkpoint-out", folder / f"{name}.nerva"))
        result = forecast_restart.native(binary, training, probes, *flags)
        require(len(result["probes"]) == len(labels) and len(result["training"]) == len(training),
                "incomplete continued trace")
        require(all(not trace["outcome"] and not trace["weight_changes"] for trace in result["probes"]),
                "read-only probe consumed future experience")
        meta = {"training_changes": sum(trace["weight_changes"] for trace in result["training"]),
                "digest": runner.digest(result), "checkpoint": result.get("checkpoint")}
        return name, assess(result["probes"], labels, data) | meta

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = dict(pool.map(run, arms))
    what_changed = results["switched"]["switched"]["correct_by_direction"]
    what_stayed = results["continued"]["original"]["correct_by_direction"]
    did_learn = what_changed.get(1, 0) >= 6 and what_changed.get(-1, 0) >= 6 and what_stayed.get(1, 0) >= 6
    return {"experiences_per_continued_arm": len(acquisitions), "probes_per_arm": len(probes),
            "criterion": did_learn, "arms": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("binary", "checkpoint", "archive", "confirmation", "reference", "work"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    parser.add_argument("--confirmation-sha256", required=True)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    ref = runner.load(args.reference)
    binary = args.binary.resolve()
    checkpoint = args.checkpoint.resolve()
    require(fingerprint(binary) == ref["binary"] and fingerprint(checkpoint) == ref["final_checkpoint_sha256"] and
            fingerprint(args.archive) == ref["archive"] and fingerprint(args.confirmation) == args.confirmation_sha256,
            "study sources do not match the recorded training state and physical data")
    data = step_evidence.confirmation_corpus(runner.load(args.archive), runner.load(args.confirmation))
    folder = args.work.resolve()
    folder.mkdir(mode=0o700, parents=True)
    result = experiment(binary, data, checkpoint, ref["final_checkpoint"]["hash"], folder)
    result.update({"binary": ref["binary"], "archive": ref["archive"], "confirmation": args.confirmation_sha256,
                   "start_checkpoint": ref["final_checkpoint_sha256"]})
    if args.verify_against:
        require(runner.encode(result) == runner.encode(runner.load(args.verify_against)), "different retained learning replay")
    runner.save(folder / "relearning.json", result)
    for arm, row in result["arms"].items():
        print(arm, row["original"]["correct_by_direction"], row["switched"]["correct_by_direction"],
              row["training_changes"], flush=True)


if __name__ == "__main__":
    main()
