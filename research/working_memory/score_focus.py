"""Evaluate the frozen two-camera predictions and matched controls."""

import argparse
from collections import Counter
from pathlib import Path
import random
import numpy as np
from .capture import validate
from .focus import center, present, protocol
from .model import Register, SOURCES, classify, features, traces, winner
from .score import totals, trials
from .stimuli import ALPHABET, Display, MEANINGS, digest, read, require, write


def raw(row):
    return np.array([[b[k] for b in row["bins"]] for k in SOURCES], dtype=np.int64).sum(axis=1)


def choose(division, inputs, n):
    x = features(inputs[:, 0], n, "population", division["joint"]["curve"])
    new = (x @ np.asarray(division["gate"])) > 0
    experts = [x @ np.asarray(division[k]["weights"]).T for k in ("initial", "only")]
    return new, np.where(new[:, None], experts[1], experts[0])


def validate_fit(original, lesson, division):
    # Independent least-squares fit on the combined training data.
    from .adapt import samples

    model = {"population": division["joint"]}
    a, y = samples(original, model, "population", "fit")
    b, z = samples(lesson, model, "population", "lesson")
    a, b = a / 256, b / 256
    penalty = np.eye(a.shape[1])
    penalty[0, 0] = 0
    w = np.linalg.solve(a.T @ a + 4.5 * b.T @ b + penalty, 4.5 * b.T @ (z != 29) - a.T @ (y != 29))
    weights = np.rint(w * min(65536, (65535 - len(w)) / abs(w).sum())).astype(np.int64)
    require(weights.tolist() == division["gate"], "router differs from supervised reference")


def metrics(records, tasks):
    result = {}
    lookup = {}
    for face in ("mono", "sans"):
        chosen = []
        for t, r in zip(tasks, records, strict=True):
            if t["face"] == face:
                chosen.append(r)
                lookup[t["index"], face, r["role"]] = int(r["correct"])
        result[face] = dict(
            total=totals(chosen),
            per_role={k: totals([r for r in chosen if r["role"] == k])["exact"] for k in MEANINGS},
        )
    require(len(lookup) == len(records) == 360, "incomplete pairing")
    groups = np.array(
        [[[lookup[i, f, k] for k in MEANINGS] for f in ("mono", "sans")] for i in range(60)]
    )
    result["both"] = totals(records)
    result["all_six"] = int(groups.all(axis=(1, 2)).sum())
    return result, groups


def evaluate(folder, controls, policy, original, lesson, out):
    d = read(folder / "division.json")
    spec = read(folder / "plan.json")
    require(spec == protocol(spec["core"]), "different focus schedule")
    n = spec["n"]
    validate_fit(original, lesson, d)
    learned = read(policy)
    require(learned["population"] == d["joint"], "unexpected joint weights")
    display = {f: Display(f) for f in ("mono", "sans")}
    answers = []
    primary = []
    survey = []
    probes = {}
    cache = {}

    def photo(index, adjust):
        frame = spec["frames"][index]
        key = (*frame, adjust)
        if key not in cache:
            ppm = present(display, frame)
            cache[key] = digest(center(ppm) if adjust else ppm)
        return cache[key]

    for i, row in enumerate(traces(folder / "observed.jsonl")):
        validate(row, n, 4 * i)
        require(photo(i, False) == row["image"], f"primary image changed at {i}")
        answers.append(row["response"])
        primary.append(raw(row))
        survey.append(row["survey"])
        if "probe" in row:
            probes[i] = row["probe"]
    require(len(primary) == len(spec["frames"]), "partial primary run")
    primary = np.stack(primary)
    views = {}
    views["joint"] = classify(primary, n, "population", d["joint"])
    views["direct"] = classify(primary, n, "receptors", learned["receptors"])
    second, views["split"] = choose(d, primary, n)
    views["initial"] = classify(primary, n, "population", d["initial"])
    views["only"] = classify(primary, n, "population", d["only"])
    eligible = []
    route = Counter()
    for i, item in enumerate(survey):
        active = winner(views["split"][i])
        common = winner(views["joint"][i])
        require(
            (item["second"], item["kind"], item["joint"]) == (bool(second[i]), active, common),
            "router disagreement",
        )
        require((i in probes) == (active != common), "missed conflict")
        if min(active, common) < 29:
            eligible.append(i)
        c, _, _, f = spec["frames"][i]
        if c != " ":
            route[f + "_count"] += 1
            route[f + "_correct"] += int(bool(second[i]) == (f == "sans"))
        if i in probes:
            route["requests_" + f] += 1
    selected = sorted(random.Random(9902).sample(eligible, len(probes)))
    rechecks = {}
    for tag in ("active", "repeat", "random"):
        alt = (
            probes
            if tag == "active"
            else {r["index"]: r for r in traces(controls / (tag + ".jsonl"))}
        )
        require(
            list(alt) == (selected if tag == "random" else list(probes)),
            "unequal camera allocation",
        )
        data = []
        for j, (i, row) in enumerate(alt.items()):
            validate(row, n, 4 * j)
            require(photo(i, tag != "repeat") == row["image"], "secondary image changed")
            data.append(raw(row))
        views[tag] = views["split"].copy()
        counts = Counter()
        if data:
            active, vals = choose(d, np.stack(data), n)
            for i, sw, scores in zip(alt, active, vals, strict=True):
                if tag == "active":
                    require(survey[i]["recheck"] == bool(sw), "wrong second route")
                old = winner(views["split"][i])
                new = winner(scores)
                real = ALPHABET.index(spec["frames"][i][0])
                counts["corrected"] += int(old != real and new == real)
                counts["damaged"] += int(old == real and new != real)
                counts["unchanged"] += int(old == new)
                views[tag][i] = scores
        rechecks[tag] = dict(counts)
    reports = {}
    groups = {}
    cases = {}
    for tag, pot in views.items():
        routes = learned["receptors"]["routes"] if tag == "direct" else d["joint"]["routes"]
        reader = Register(routes)
        decisions = [reader.step(row) for row in pot]
        if tag == "active":
            require(decisions == answers, "check of native memory failed")
        cases[tag] = trials(spec, decisions)
        reports[tag], groups[tag] = metrics(cases[tag], spec["tasks"])
        results = reports[tag]
        print(
            tag,
            *(results[k]["total"]["exact"] for k in ("mono", "sans")),
            results["both"]["exact"],
            flush=True,
        )
    draws = np.random.default_rng(9903).integers(60, size=(2000, 60))
    for tag, group in groups.items():
        delta = groups["active"] - group
        diff = delta.mean(axis=(1, 2))
        reports[tag]["active_advantage"] = dict(
            difference=float(diff.mean()),
            interval=np.quantile(diff[draws].mean(axis=1), [0.025, 0.975]).tolist(),
            gained=int((delta > 0).sum()),
            lost=int((delta < 0).sum()),
        )
    result = dict(
        results=reports,
        route=dict(route),
        frames=len(primary),
        eligible=len(eligible),
        extra=len(probes),
        changes=rechecks,
    )
    write(out / "cases.json", cases)
    write(out / "report.json", result)
    print("verified", len(primary), len(probes), dict(route), rechecks, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "controls", "policy", "original", "lesson", "out"):
        p.add_argument(name, type=Path)
    evaluate(**vars(p.parse_args()))
