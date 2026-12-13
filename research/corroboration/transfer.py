"""Second panel, matched-budget diagnostic and a one-parameter control."""

from pathlib import Path
import argparse
from hashlib import sha256
import yaml
from capability_lab.experiment import check, save
from .pairs import pairs, groups, fold, votes, gold
from .synapses import learn
from .panel import dialogue, orientation, order
from .evaluate import write, matched, read

BIRDS = {
    "gt.yaml": "c9eb769c845ca99495a07b5c28c4290c78436fd8eac65c0747736c4ef8126340",
    "labels.yaml": "8b1b28e4b869b19bb03beac476c7073149cef784f9524ebe17380a1292a6126c",
}


def birds(root):
    for name, digest in BIRDS.items():
        check(sha256((root / name).read_bytes()).hexdigest() == digest, "unexpected panel")
    views = yaml.safe_load((root / "labels.yaml").read_bytes())
    ref = yaml.safe_load((root / "gt.yaml").read_bytes())
    check(
        len(views) == 39
        and len(ref) == 108
        and all(set(row) == set(ref) for row in views.values()),
        "missing reports",
    )
    data = {str(k): [[i, int(views[src][k])] for i, src in enumerate(sorted(views))] for k in ref}
    return data, {str(k): int(label) for k, label in ref.items()}


def lesson(rows):
    for signals in rows:
        majority = sum(2 * bit - 1 for _, bit in signals)
        for j, bit in signals:
            delta = majority - (2 * bit - 1)
            if delta:
                yield [[[j, bit]], int(delta > 0)]


def accuracy(n, events):
    # A single estimate of agreement, shared by positive and negative reports.
    ok = [1] * n
    total = [2] * n
    for [(i, x)], y in events:
        ok[i] += int(x == y)
        total[i] += 1
    w = []
    for a, b in zip(ok, total, strict=True):
        w.extend([[a / b, 1 - a / b], [1 - a / b, a / b]])
    return w


def run_panel(binary, data, group, labels, n):
    keys = sorted(data)
    plans = {k: {} for k in ("ask", "random", "agreement", "top", "matched", "majority", "peer")}
    bills = {k: 0 for k in ("ask", "random", "agreement", "matched")}
    details = []
    for f in range(5):
        test = [k for k in keys if fold(group[k]) == f]
        train = [k for k in keys if fold(group[k]) != f]
        events = list(lesson(data[k] for k in train))
        (learned,) = learn(binary, [(n, events)])
        w = learned["weights"]
        simple = accuracy(n, events)
        available = {k: [i for i, _ in data[k]] for k in test}
        sources = {k: dict(data[k]) for k in test}

        def fetch(k, j):
            return sources[k][j]

        streams = {}
        for name, wt, shuffle in [
            ("ask", w, False),
            ("random", w, True),
            ("agreement", simple, False),
        ]:
            streams[name] = dialogue(binary, test, available, wt, fetch, shuffle)
            bills[name] += sum(v["requests"] for v in streams[name].values())
            plans[name].update({k: v["bit"] for k, v in streams[name].items()})
        for k in test:
            limit = streams["ask"][k]["requests"]
            plans["top"][k] = streams["ask"][k]["top"]
            perm = order(k, available[k], w, True)
            used = [orientation(w, j, fetch(k, j)) for j in perm[:limit]]
            bills["matched"] += len(used)
            plans["matched"][k] = int(sum(used) >= 2) if limit == 3 else used[0]
            plans["majority"][k] = int(sum(2 * x - 1 for _, x in data[k]) > 0)
        from .synapses import probe, advantage

        (r,) = probe(binary, [(w, [data[k] for k in test])])
        plans["peer"].update(
            {k: int(advantage(pair) > 0) for k, pair in zip(test, r["volts"], strict=True)}
        )
        details.append(
            dict(
                learned=learned,
                streams=streams,
                training_reports=sum(len(data[k]) for k in train),
                fold=f,
            )
        )
    check(bills["ask"] == bills["matched"], "changed cost")
    stats = matched(keys, labels, group, plans, [("ask", k) for k in plans if k != "ask"])
    stats.update(requests=bills, training=[d["training_reports"] for d in details])
    return stats, dict(plans=plans, details=details)


def run(binary, root, blue, panel, out):
    d, y = birds(blue)
    info, r = run_panel(binary, d, {k: k for k in y}, y, 39)
    write(out / "birds.json", info)
    save(out / "birds.json.gz", r)
    stats, log = run_panel(binary, votes(root), groups(pairs(root)), gold(root), 164)
    old = read(panel / "decisions.json")["predictions"]
    for k, key in [
        ("ask", "ask"),
        ("random", "random"),
        ("top", "ask_one"),
        ("majority", "majority"),
        ("peer", "peer"),
    ]:
        check(log["plans"][k] == old[key], "changed reference")
    write(out / "text.json", stats)
    save(out / "text.json.gz", log)
    print(info["paired"]["ask-random"], stats["paired"]["ask-agreement"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "blue", "panel", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
