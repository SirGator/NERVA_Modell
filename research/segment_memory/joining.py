"""Join successive mentions of the same role without copying intervening tokens."""

from collections import Counter
import argparse
from pathlib import Path
from allocation.corpus import draw
from allocation.freeze import verify
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from role_feedback.fit import summary
from .trees import annotated

MODES = ("role", "lexical")


def adjacent(marks):
    prior = {}
    for i, (_, _, role) in enumerate(marks):
        if role in prior:
            yield prior[role], i
        prior[role] = i


def represent(q, name, marks, u, v, mode):
    a, b, r = marks[u]
    c, d, s = marks[v]
    check(mode in MODES and r == s and 0 <= a < b <= c < d <= len(q.terms), "invalid join")
    f = {("bias",), ("r", r), ("r2", r)}
    if mode == "lexical":
        t = q.terms
        gap = t[b:c]
        f.update(
            [
                ("parent", name),
                ("typed", r, name),
                ("between", v - u),
                ("length", min(6, len(gap))),
                ("gap", r, min(6, len(gap))),
                ("left", t[b - 1]),
                ("right", t[c]),
                ("start", t[a]),
                ("end", t[d - 1]),
                ("span1", min(5, b - a)),
                ("span2", min(5, d - c)),
                ("gap_start", gap[:1]),
                ("gap_end", gap[-1:]),
            ]
        )
        for pos, piece in enumerate((t[a:b], gap, t[c:d])):
            for term in piece:
                f.update(
                    [
                        ("part", pos, term),
                        ("context", r, pos, term),
                        ("suffix", pos, term[-3:]),
                        ("number", pos, term.isnumeric()),
                    ]
                )
        f.update(("other", x) for _, _, x in marks[u + 1 : v])
    return sorted(map(repr, f))


def encode(active, vocab):
    index = {k: i for i, k in enumerate(vocab)}
    return [[index[k] for k in keys if k in index] for keys in active]


def course(data):
    lines, truth, trees = annotated(data, "train")
    cases = []
    ignored = 0
    for q in lines:
        intent, marks = truth[q.key]
        pieces = Counter(r for _, _, r in marks)
        counts = Counter(r for r, _, _ in trees[q.key][1])
        for u, v in adjacent(marks):
            r = marks[v][2]
            if counts[r] not in (1, pieces[r]):
                ignored += 1
                continue
            cases.append(((q, intent, marks, u, v), int(counts[r] == 1)))
    return cases, ignored


def train(binary, data, out):
    cases, skipped = course(data)
    orders = [sorted(range(len(cases)), key=lambda i: draw(str(i), 16201 + j)) for j in range(8)]
    files = {}
    for mode in MODES:
        f = [represent(*t, mode) for t, _ in cases]
        vocab = sorted({k for keys in f for k in keys})
        req = dict(
            op="fit",
            rule="margin",
            outputs=2,
            inputs=len(vocab),
            save=True,
            probes=[],
            checkpoints=[],
            lessons=[[x, y] for x, (_, y) in zip(encode(f, vocab), cases, strict=True)],
            rounds=orders,
        )
        (reply,) = call(binary, "allocate", [req])
        net = dict(mode=mode, vocab=vocab, course=signature(req), state=reply["state"])
        save(out / (mode + ".json.gz"), net)
        files[mode] = summary(net)
    record = dict(files=files, n=len(cases), positive=sum(y for _, y in cases), skipped=skipped)
    write(out / "links.json", record)
    print(record)


def gaps(binary, folder, lines, answers, names, mode):
    cases = []
    for q, (i, marks) in zip(lines, answers, strict=True):
        name = names[i] if i is not None else ""
        cases.extend((q, name, marks, u, v) for u, v in adjacent(marks))
    if mode in ("separate", "always"):
        return [1 if mode == "always" else -1] * len(cases)
    check(mode in MODES, "bad joining mode")
    if not cases:
        return []
    net = read(folder / (mode + ".json.gz"))
    check(
        summary(net) == load(folder / "links.json")["files"][mode] and net["mode"] == mode,
        "changed link reader",
    )
    qs = encode([represent(*x, mode) for x in cases], net["vocab"])
    (ans,) = call(binary, "allocate", [dict(op="probe", state=net["state"], probes=qs)])
    verify(net["state"], qs, ans)
    return [b - a for a, b in ans["currents"]]


def groups(marks, flags):
    parent = list(range(len(marks)))
    for (u, v), on in zip(adjacent(marks), flags, strict=True):
        if on:
            parent[v] = parent[u]
    blocks = {}
    for i, k in enumerate(parent):
        blocks.setdefault(k, []).append(i)
    return list(blocks.values())


def apply(lines, answers, names, values, cutoff):
    layouts = []
    states = []
    pos = 0
    for q, (i, marks) in zip(lines, answers, strict=True):
        name = names[i] if i is not None else ""
        stop = pos + sum(1 for _ in adjacent(marks))
        layout = groups(marks, [x > cutoff for x in values[pos:stop]])
        pos = stop
        keys = []
        for indexes in layout:
            spans = [marks[k] for k in indexes]
            check(
                all(0 <= a < b <= len(q.terms) and r == spans[0][2] for a, b, r in spans),
                "invalid pieces",
            )
            terms = tuple(t for a, b, _ in spans for t in q.terms[a:b])
            keys.append((name, spans[0][2], terms))
        layouts.append(layout)
        states.append((name, keys))
    check(pos == len(values), "missing links")
    return states, layouts


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "out"):
        p.add_argument(name, type=Path)
    train(**vars(p.parse_args()))
