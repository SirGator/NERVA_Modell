"""Blind M2 replay and independent trace verification for the paired path task."""
import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import subprocess

import numpy as np
from observatory import journal
from .paths import ALPHABET, SEEDS, LENGTHS, CONDITIONS, MODES, cases, score, parse
from .visual import winner


def require(cond, issue):
    if not cond:
        raise ValueError(issue)


def verify(case, mode, trace):
    """Reconstruct every step in float64 using an independent weight matrix."""
    states = len(ALPHABET)
    first = states+2
    pairs = list(itertools.combinations(range(first), 2))
    weights = np.zeros((first+len(pairs), states))
    error = 0.

    def channels(state, digit):
        key = (ALPHABET.index(state), states+int(digit))
        return list(key) if mode == "linear" else [first+pairs.index(key)]

    def check(cells, record, field):
        nonlocal error
        ref = weights[cells].sum(axis=0)
        obs = np.array(record[field])
        require(record["active"] == cells, "wrong binding cell")
        require(ref.shape == obs.shape and np.isfinite(obs).all(), "invalid drive")
        error = max(error, float(abs(ref-obs).max()))
        return ref

    for (s, digit, target), event in zip(case.rules, trace["training"], strict=True):
        cells = channels(s, digit)
        old = check(cells, event, "before")
        if mode != "frozen":
            observed = np.eye(states)[ALPHABET.index(target)]
            weights[cells] += (observed - (0 if mode == "add" else old))/len(cells)
        check(cells, event, "after")
    answers = []
    for (s, ops), prediction in zip(case.queries, trace["output"], strict=True):
        state = s
        letters = []
        steps = prediction["steps"]
        for i, digit in enumerate(ops):
            cells = channels(state, digit)
            require(i < len(steps), "missing motor decision")
            event = steps[i]
            scores = check(cells, event, "scores")
            port = winner(scores)
            require(port == event["port"] == winner(event["scores"]), "winner differs")
            if port is None:
                break
            letters.append(ALPHABET[port])
            if mode != "open_loop":
                state = letters[-1]
        answer = "".join(letters)
        require(len(steps) == min(len(ops), len(answer)+1) and answer == prediction["answer"],
                "inconsistent action trace")
        answers.append(answer)
    require(error < 1e-4, "voltage differs from independent calculation")
    return answers, error


def reference(folder, case, model):
    record = json.loads((folder/f"{case.seed}-{case.condition}.json").read_text())
    require(record["prompt"] == case.prompt() and record["model"] == model, "reference identity mismatch")
    result = {}
    for key in ("strict", "relaxed"):
        values = score(case, parse(record["response"], relaxed=key == "relaxed"))
        require(values == record[key], "changed reference scores")
        result["qwen_"+key] = values
    return result


def summarize(records):
    totals = {}
    for seed in SEEDS:
        first, second = [records[str(seed)][k] for k in CONDITIONS]
        for mode, old in first["scores"].items():
            new = second["scores"][mode]
            stats = totals.setdefault(mode, Counter())
            for a, b in zip(old, new, strict=True):
                changed = a["answer"] != b["answer"]
                group = "affected" if changed else "preserved"
                stats[group] += b["exact"]
                stats[group+"_both"] += a["exact"] and b["exact"]
                for key, row in zip(CONDITIONS, (a, b), strict=True):
                    stats["queries"] += 1
                    stats["correct"] += row["exact"]
                    stats["steps"] += row["steps"]
                    stats["tokens"] += row["tokens"]
                    stats["depth_"+str(row["steps"])] += row["exact"]
                    stats[key] += row["exact"]
    return totals


def evaluate(binary, folder):
    digest = journal.fingerprint(binary)
    identity = json.loads((folder/"settings.json").read_text())["model"]["digest"]
    records = {}
    for seed in SEEDS:
        records[str(seed)] = {}
        original, edit = cases(seed)
        require(original.queries == edit.queries, "unmatched queries")
        for case in (original, edit):
            results = reference(folder, case, identity)
            traces = {}
            for mode in MODES:
                payload = dict(mode=mode, stream=case.body())
                output = subprocess.check_output([binary], text=True, input=journal.compact(payload)+"\n")
                trace = json.loads(output)
                answers, error = verify(case, mode, trace)
                traces[mode] = dict(error=error, trace=trace)
                results[mode] = score(case, answers)
            # Reverse search, distinct from the evaluator's forward-built dictionary.
            answers = []
            for state, digits in case.queries:
                answer = ""
                for digit in digits:
                    state = next(v for s, d, v in reversed(case.rules) if s == state and d == digit)
                    answer += state
                answers.append(answer)
            results["lookup"] = score(case, answers)
            require(all(r["exact"] for r in results["lookup"]), "wrong evaluator target")
            records[str(seed)][case.condition] = dict(scores=results, verified=traces)
    require(journal.fingerprint(binary) == digest, "changed model")
    return dict(binary=digest, model=identity, summary=summarize(records), records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("reference", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.binary.resolve(), args.reference), allow_nan=False))
