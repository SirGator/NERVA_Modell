"""Four complete offers at fixed weights. Predict first, use oracle labels only in assess."""

import argparse
from collections import Counter
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read, save, signature
from clarification.crossfit import probe
from corroboration.evaluate import read as load, write
from role_memory.corpus import decode
from role_memory.integration import combine
from role_memory.signals import best_path, currents, extract, legal
from .assessment import paired
from .circuit import model
from .context import offer
from .corpus import sample, fingerprint, subsets
from .path_study import BASE, branch
from .selection import matches


def two_paths(emission, edges):
    """Two legal Viterbi paths, ties ordered lexicographically from the final tag."""
    m = emission.shape[1]
    columns = np.arange(m)
    best = emission[0] + edges[m]
    second = np.full(m, -np.inf)
    history = []
    for word in emission[1:]:
        options = best[:, None] + edges[:m]
        i = options.argmax(axis=0)
        high = options[i, columns]
        # Only the winning predecessor can offer its second path before all
        # remaining first paths. At that predecessor expose the next prefix.
        options[i, columns] = second[i] + edges[i, columns]
        j = options.argmax(axis=0)
        history.append(np.stack((2 * i, 2 * j + (j == i)), axis=1).ravel())
        best, second = word + high, word + options[j, columns]
    final = np.stack((best, second), axis=1).ravel()
    result = []
    for _ in range(2):
        k = int(final.argmax())
        check(np.isfinite(final[k]), "missing second path")
        final[k] = -np.inf
        path = [k // 2]
        for table in reversed(history):
            k = int(table[k])
            path.append(k // 2)
        result.append(path[::-1])
    check(
        result[0] != result[1] and result[0] == best_path(emission, edges), "inconsistent backtrace"
    )
    return result


def four(values):
    if offer(values)[0] is None:
        return [None] * 4
    check(len(values) >= 4, "four channels required")
    return np.argsort(-np.asarray(values, dtype=np.float32), kind="stable")[:4].tolist()


def predict(binary, data, folder, snapshots, out):
    lines, truth, _ = sample(data, "test")
    check(truth is None, "test exposure")
    models = folder / "models"
    info = load(models / "readers.json")
    config = load(folder / "tuning/choice.json")
    doc = read(snapshots / "paths.json.gz")
    check(
        doc["inputs"] == fingerprint(lines) and doc["selection"] == signature(config),
        "changed offers",
    )
    policy = load(folder / "development/policy.json")
    traj = folder / "trajectory"
    check(
        policy["models"] == signature(info)
        and config["inputs"]
        == dict(policy=signature(policy), training=signature(load(traj / "training.json"))),
        "wrong models",
    )
    selected = config["chosen"]
    kind = "old" if selected == "original" else selected.split("_")[0]
    setting = BASE if selected == "original" else config["settings"][kind]
    names = info["roles"]
    orders = [four(v) for v in probe(binary, model(models, info, "best"), lines)]
    both = lines + lines
    result = []
    direct = model(models, info, "joint")
    sequence = model(models, info, "sequence") if kind == "old" else branch(traj, info)
    for start in (0, 2):
        ids = [row[j] for j in (start, start + 1) for row in orders]
        words, _ = currents(binary, direct, both, ids)
        seq, transitions = currents(binary, sequence, both, ids)
        values, edge = combine(words, seq, transitions, setting["mix"], setting["offset"])
        if start == 0:
            pairs = []
            pos = 0
            edges = legal(edge)
            for q, c in zip(both, ids, strict=True):
                end = pos + len(q.terms)
                paths = two_paths(values[pos:end], edges)
                pairs.append([[c, [list(s) for s in decode(p, names)]] for p in paths])
                pos = end
            check(pos == len(values), "missing words")
            result.extend(
                [
                    [pair[k] for pair in subset]
                    for k in (0, 1)
                    for subset in (pairs[: len(lines)], pairs[len(lines) :])
                ]
            )
        else:
            additional = extract(both, ids, names, values, edge)
            result.extend((additional[: len(lines)], additional[len(lines) :]))
        print("computed", start + 1, start + 2, flush=True)
    check(
        all(x in (a, b) for a, b, x in zip(*result[:2], doc["answers"]["chosen"], strict=True)),
        "application not covered",
    )
    save(
        out / "offers.json.gz",
        dict(
            inputs=doc["inputs"],
            selection=doc["selection"],
            intents=info["intents"],
            answers=result,
        ),
    )


def classify(q, cases, truth, labels):
    a, b, c, d, e, f = cases
    check(a[0] == c[0] and b[0] == d[0] and a != c and b != d, "missing runner-up")
    options = [x[0] for x in (a, b, e, f)]
    check(
        all(i is None for i in options) or (None not in options and len(set(options)) == 4),
        "overlapping intents",
    )
    hits = [matches(q, case, truth, labels) for case in cases]
    check(sum(hits) <= 1, "overlap")
    category = "absent"
    for i, spans in (a, b):
        if i is None or labels[i] != truth[q.key][0]:
            continue
        target = truth[q.key][1]
        if list(map(tuple, spans)) == target:
            category = "exact"
        elif len(spans) != len(target):
            category = "count"
        elif [tuple(s[:2]) for s in spans] != [s[:2] for s in target]:
            category = "boundary"
        else:
            category = "type"
    base = any(hits[:2])
    check(base == (category == "exact"), "initial count")
    return category, base, any(hits[2:4]), any(hits[4:])


def assess(data, sealed, out):
    doc = read(sealed / "offers.json.gz")
    lines, truth, nested = sample(data, "test", True)
    check(fingerprint(lines) == doc["inputs"], "input mismatch")
    rows = [
        classify(q, cases, truth, doc["intents"])
        for q, *cases in zip(lines, *doc["answers"], strict=True)
    ]
    report = {}
    for part, ids in subsets(data, lines, nested).items():
        local = [rows[i] for i in ids]
        groups = [lines[i].group for i in ids]
        base, extra, wide = np.array([r[1:] for r in local], dtype=np.int64).T
        a, b = base + extra, base + wide
        report[part] = dict(
            n=len(local),
            first_two=dict(Counter(r[0] for r in local)),
            recovered_by_second=dict(Counter(r[0] for r in local if r[2])),
            two_by_two=int(a.sum()),
            four_by_one=int(b.sum()),
            paired=paired(a[:, None], b[:, None], groups),
        )
        print(part, report[part])
    write(out / "offers.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for name, fn, args in [
        ("predict", predict, "binary data folder snapshots out"),
        ("assess", assess, "data sealed out"),
    ]:
        cmd = sub.add_parser(name)
        cmd.set_defaults(fn=fn)
        for arg in args.split():
            cmd.add_argument(arg, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
