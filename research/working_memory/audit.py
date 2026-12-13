"""Audit decay, decisions without decay, and the paired font experiment."""

import argparse
from collections import Counter, deque
from pathlib import Path
import numpy as np
from .model import SOURCES, Register, classify, decay, signals, traces, winner
from .score import trials, totals
from .stimuli import ALPHABET, LETTERS, MEANINGS, plan, read, require, write


def margins(folder, policy):
    spec = read(folder / "plan.json")
    require(spec == plan(spec["part"]), "wrong trial")
    source = "population"
    rule = read(policy)[source]
    path = folder / "observed.jsonl"
    values = classify(signals(path), spec["n"], source, rule)
    pending = deque(maxlen=8)
    direction = None
    gaps = []
    counts = Counter()
    max_age = 0
    direct = []
    native = []
    for i, (scores, row, image) in enumerate(
        zip(values, traces(path), spec["frames"], strict=True)
    ):
        detected = winner(scores)
        native.append(row["response"])
        counts["input_errors"] += int(ALPHABET[detected] != image[0])
        predicted = None
        if direction is not None:
            start, initial, gap = pending.popleft() if direction == 0 else pending.pop()
            age = i - start
            max_age = max(max_age, age)
            counts["read"] += 1
            counts["read_certified"] += int(gap >= 129 and age <= 32)
            faded = initial.copy()
            for _ in range(age):
                faded = decay(faded)
            predicted = winner(initial)
            actual = winner(faded)
            require(
                (actual if actual < 26 else None) == row["response"]["output"],
                "wrong aged response",
            )
            counts["rank_changes"] += int(predicted != actual)
            if age <= 32 and gap >= 129:
                require(actual == predicted, "counterexample to signed margin")
            if not pending:
                direction = None
        elif detected < 26:
            initial = scores[:26]
            a, b = np.sort(initial)[-2:]
            gap = int(b - a)
            gaps.append(gap)
            counts["written"] += 1
            counts["write_certified"] += int(gap >= 129)
            counts["wrong_writes"] += int(LETTERS[detected] != image[0])
            counts["overflow"] += int(len(pending) == 8)
            pending.append((i, initial, gap))
        elif detected < 29:
            route = winner(np.asarray(rule["routes"][detected - 26]))
            if route >= 2:
                pending.clear()
            elif pending:
                direction = route
        state = dict(event=detected, output=predicted, direction=direction, stored=len(pending))
        direct.append(state)
        counts["decision_changes"] += int(state != row["response"])
    no_decay = trials(spec, direct)
    tasks = trials(spec, native)
    counts["trial_changes"] = sum(a != b for a, b in zip(no_decay, tasks, strict=True))
    for task, record in zip(spec["tasks"], tasks, strict=True):
        any_error = any(
            ALPHABET[native[i]["event"]] != spec["frames"][i][0]
            for i in range(task["start"], task["end"])
        )
        counts["failed_despite_clean_input"] += int(not any_error and not record["correct"])
        counts["failed"] += int(not record["correct"])
    return dict(part=spec["part"], counts=dict(counts), min_margin=min(gaps), max_age=max_age)


def compare_fonts(candidates, old, new):
    data = {}
    for folder, part in ((old, "old"), (new, "new")):
        spec = read(folder / "plan.json")
        require(spec == plan(part), "unexpected test")
        raw = signals(folder / "observed.jsonl")
        native = [r["response"] for r in traces(folder / "observed.jsonl")]
        data[part] = (spec, raw, native)
    require(data["old"][0]["tasks"] == data["new"][0]["tasks"], "unpaired tests")
    require(
        not {t["word"] for t in plan("test")["tasks"]}.intersection(
            t["word"] for t in plan("old")["tasks"]
        ),
        "repeated test word",
    )
    reports = {}
    groups = {}
    for name, policy in read(candidates).items():
        for source in SOURCES:
            key = source + "_" + name
            results = {}
            by_word = []
            for part, (spec, raw, native) in data.items():
                model = policy[source]
                scores = classify(raw, spec["n"], source, model)
                reader = Register(model["routes"])
                predicted = [reader.step(s) for s in scores]
                if key == "population_retain8":
                    require(native == predicted, "different final reader")
                records = trials(spec, predicted)
                results[part] = dict(
                    total=totals(records),
                    per_role={
                        m: totals([r for r in records if r["role"] == m])["exact"] for m in MEANINGS
                    },
                )
                outcome = {(r["index"], r["role"]): int(r["correct"]) for r in records}
                require(len(outcome) == len(records) == 180, "incomplete grouping")
                by_word.append(
                    np.array([outcome[i, m] for i in range(60) for m in MEANINGS]).reshape(60, 3)
                )
            groups[key] = np.stack(by_word, axis=1)
            reports[key] = results
    draws = np.random.default_rng(9803).integers(60, size=(2000, 60))
    for key, v in groups.items():
        baseline = groups["population_retain8"]
        delta = baseline - v
        for label, d in (
            ("old", delta[:, 0]),
            ("new", delta[:, 1]),
            ("both", delta.reshape(60, 6)),
        ):
            diff = d.mean(axis=1)
            reports[key].setdefault(label, {})["retained_advantage"] = dict(
                difference=float(diff.mean()),
                interval=np.quantile(diff[draws].mean(axis=1), [0.025, 0.975]).tolist(),
                gained=int((d > 0).sum()),
                lost=int((d < 0).sum()),
            )
        print(key, *(reports[key][k]["total"]["exact"] for k in ("old", "new")), flush=True)
    return reports


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for fn, names in ((margins, "folder policy out"), (compare_fonts, "candidates old new out")):
        sub = subs.add_parser(fn.__name__)
        for name in names.split():
            sub.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    out = opt.pop("out")
    result = {"margins": margins, "compare_fonts": compare_fonts}[opt.pop("action")](**opt)
    write(out, result)
