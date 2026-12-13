"""Separate exact recall, bounded transfer, open-set rejection and deployed online rule."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

from allocation.corpus import partition, strict, draw
from capability_lab.experiment import read, save, check, signature
from corroboration.evaluate import write, read as load
from .sources import rows, translated
from .crossfit import probe
from .policy import choose, mix
from .context import channels, cue, route, project, restricted, ask, resolve
from .assessment import measure, audit, compare
from .dispatch import arrange
from .sources import view


def ceiling(x, y):
    counts = defaultdict(Counter)
    for k, t in zip(x, y, strict=True):
        counts[k][t] += 1
    return sum(max(c.values()) for c in counts.values())


def retain(binary, probes, y):
    seq = list(zip(probes, y, strict=True))
    kept = {}
    for direction, lessons in (("normal", seq), ("reversed", seq[::-1])):
        image, frame = route(binary, None, lessons, probes)
        _, after = route(binary, image, [], probes[::-1])
        check(after["probes"][::-1] == frame["probes"], "lost on restart")
        check(all(p["exact"] is not None for p in after["probes"]), "missing exact probe")
        kept[direction] = dict(
            correct=sum(p["choice"] == c for p, c in zip(frame["probes"], y, strict=True)),
            used=frame["used"],
            image=image,
        )
    return kept


def actual(binary, data, raw, conflicts, targets):
    linked = {q.key: q.alternatives for q in rows(data, raw, translated(raw), "train")}
    paired = [q for q in conflicts if len(linked[q.key]) == 1]
    a = [q.group for q in paired]
    x = [channels(q.text) for q in paired]
    z = [channels(linked[q.key][0], True) for q in paired]
    keys = [tuple(u + v) for u, v in zip(x, z, strict=True)]
    y = [targets[q.key] for q in paired]
    probes = [cue(u, v, None) for u, v in zip(x, z, strict=True)]
    outcomes = retain(binary, probes, y)
    upper = ceiling(keys, y)
    report = dict(
        total=len(conflicts),
        full_ceiling=ceiling([q.group for q in conflicts], [targets[q.key] for q in conflicts]),
        paired=len(a),
        groups=len(set(a)),
        first=ceiling(a, y),
        both=upper,
    )
    for name, r in outcomes.items():
        check(r["correct"] <= upper, "violates determinism")
        report[name] = dict(correct=r["correct"], used=r["used"])
    return report


def transfer(binary, data, raw, model, gate, guard):
    training, names, targets = partition(data, "train", True)
    check(names == model["names"], "category order")
    labels = defaultdict(set)
    for q in training:
        labels[q.group].add(targets[q.key])
    conflicts = [q for q in training if len(labels[q.group]) > 1]
    original = actual(binary, data, raw, conflicts, targets)
    beginnings = {q.group: q for q in conflicts}
    check(
        len(beginnings) == 14 and all(len(labels[q]) == 2 for q in beginnings), "collision groups"
    )

    def teach(j):
        return min(
            (p for p in training if p.group not in beginnings and targets[p.key] == j),
            key=lambda p: draw(p.key, 13090),
        )

    lessons = [(q, teach(j), j) for q in beginnings.values() for j in sorted(labels[q.group])]
    probes = [cue(channels(q.text), channels(b.text, True), None) for q, b, j in lessons]
    copies = retain(binary, probes, [j for q, b, j in lessons])
    check(all(r["used"] == r["correct"] == 28 for r in copies.values()), "exact pairs lost")
    image = copies["normal"]["image"]
    hints = strict(data)
    prompts = list(beginnings.values())
    first = probe(binary, model, prompts)
    second = probe(binary, model, hints)
    evidence = [channels(q.text, True) for q in hints]
    predicted = []
    # Predict for every candidate hint before accessing any test label.
    for q, x in zip(prompts, first, strict=True):
        key = channels(q.text)
        pool = project(image, key)
        check(
            len(pool) == 2 and project(copies["reversed"]["image"], key) == pool,
            "context projection",
        )
        choices = [resolve(x, z, pool, gate, guard)[0] for z in second]
        stimuli = [cue(key, b, c) for b, c in zip(evidence, choices, strict=True)]
        _, output = route(binary, image, [], stimuli)
        check(all(r["exact"] is None for r in output["probes"]), "hint seen")
        predicted.append(
            dict(
                group=q.key,
                pool=pool,
                first=[choose(x)] * len(second),
                second=[choose(z) for z in second],
                joined=[choose(mix(x, z, gate["weight"])) for z in second],
                restricted=[restricted(z, pool) for z in second],
                cautious=[p["choice"] for p in output["probes"]],
            )
        )
    snapshot = dict(
        train=[[q.key, b.key, j] for q, b, j in lessons],
        ids=[p.key for p in hints],
        predictions=predicted,
    )
    return dict(observed=original, recall={k: v["correct"] for k, v in copies.items()}), snapshot


def evaluate(data, snapshot):
    ids = snapshot["ids"]
    predicted = snapshot["predictions"]
    _, _, truth = partition(data, "test", True)
    y = [truth[k] for k in ids]
    known, foreign = [], []
    order = sorted(range(len(ids)), key=lambda i: draw(ids[i], 13091))
    for row in predicted:
        known.append([[i for i, t in enumerate(y) if t == j] for j in row["pool"]])
        foreign.append([i for i in order if y[i] not in row["pool"]][:64])
    check(
        all(sub for group in known for sub in group) and all(len(k) == 64 for k in foreign),
        "coverage",
    )
    report = {}
    for mode in ("first", "second", "joined", "restricted", "cautious"):
        pos, neg, balanced = [], [], []
        for row, groups, other in zip(predicted, known, foreign, strict=True):
            for candidates in groups:
                pos.extend((i, row[mode][i]) for i in candidates)
                balanced.append(fmean(row[mode][i] == y[i] for i in candidates))
            neg.extend((i, row[mode][i]) for i in other)
        report[mode] = dict(
            n=len(pos),
            unique=len(set(i for i, j in pos)),
            correct=sum(j == y[i] for i, j in pos),
            answered=sum(j is not None for i, j in pos),
            balanced=fmean(balanced),
            foreign=len(neg),
            foreign_unique=len(set(i for i, j in neg)),
            foreign_answered=sum(j is not None for i, j in neg),
            foreign_correct=sum(j == y[i] for i, j in neg),
        )
    return report


def online(source, early, later, gate, guard):
    ids = audit(source, early, later)
    a = view(source, "test", "first")
    check(early["config"] == signature(gate), "wrong gate")
    selected = [i for i, r in enumerate(early["rows"]) if ask(r, gate, [], None)]
    check(early["actions"][gate["chosen"] + "-online"] == selected, "online mismatch")
    replies = {}
    for name, order in [("matched", range(len(ids))), ("swapped", arrange(a))]:
        decisions = [r["choice"] for r in early["rows"]]
        accepted = []
        for i in selected:
            x, z = early["values"][i], later["values"][order[i]]
            decisions[i], source = resolve(x, z, [], gate, guard)
            if source == "joined":
                accepted.append(i)
        refused = set(selected) - set(accepted)
        visible = [None if i in refused else c for i, c in enumerate(decisions)]
        replies[name] = dict(accepted=accepted, decisions=decisions, visible=visible)
    return dict(
        keys=ids, selected=selected, base=[r["choice"] for r in early["rows"]], replies=replies
    )


def assess_online(data, doc):
    _, _, truth = partition(data, "test", True)
    y = [truth[k] for k in doc["keys"]]
    result = {}
    for name, row in doc["replies"].items():
        count, actual = measure(doc["base"], row["decisions"], y, doc["selected"])
        shown, _ = measure(doc["base"], row["visible"], y, doc["selected"])
        shown["answered"] = sum(x is not None for x in row["visible"])
        count.update(
            accepted=len(row["accepted"]),
            cli=shown,
            paired=compare(actual, [t == p for p, t in zip(doc["base"], y, strict=True)]),
        )
        result[name] = count
    return result


def run(binary, data, raw, base, training, alignment, source, first, later, out):
    model = read(base / "best.json.gz")
    gate = read(training / "gate.json.gz")
    guard = load(alignment / "development.json")
    check(gate["base"] == signature([model["training"], model["names"], model["state"]]), "base")
    report, snapshot = transfer(binary, data, raw, model, gate, guard)
    live = online(source, read(first / "first.json.gz"), read(later / "later.json.gz"), gate, guard)
    save(out / "context.json.gz", dict(transfer=snapshot, online=live))
    report.update(transfer=evaluate(data, snapshot), online=assess_online(data, live))
    write(out / "context.json", report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in (
        "binary",
        "data",
        "raw",
        "base",
        "training",
        "alignment",
        "source",
        "first",
        "later",
        "out",
    ):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
