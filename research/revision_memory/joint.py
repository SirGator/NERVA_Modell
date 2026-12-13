"""An optional simultaneous check for new duplicate answers in a sentence."""

import argparse
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from event_memory.assessment import metrics, compare
from event_memory.pairs import labels, pairs
from .assessment import load_choices


def conflicts(x, t):
    groups = defaultdict(list)
    for i, (q, r) in enumerate(zip(x, t, strict=True)):
        check(r["anchor"] is not None, "joint review needs sentence anchors")
        groups[tuple(q["tokens"]), r["anchor"]].append(i)
    for ids in groups.values():
        for i, j in combinations(ids, 2):
            if t[i]["code"] != t[j]["code"] and t[i]["spans"][0] != t[j]["spans"][0]:
                yield i, j


def simultaneous(x, t, picks):
    check(len(x) == len(picks), "length mismatch")
    old = [r["spans"][0] for r in t]
    new = [r["spans"][k] for r, k in zip(t, picks, strict=True)]
    kept = list(picks)
    for i, j in conflicts(x, t):
        if new[i] in (old[j], new[j]):
            kept[i] = 0
        if new[j] in (old[i], new[i]):
            kept[j] = 0
    return kept


def count(x, t, picks):
    before = sum(1 for _ in conflicts(x, t))
    after = sum(t[i]["spans"][picks[i]] == t[j]["spans"][picks[j]] for i, j in conflicts(x, t))
    return dict(compared=before, collisions=after)


def apply(old, root, out):
    for name in ("bank", "free"):
        for part in ["test", "gs"] if name == "bank" else ["test"]:
            data = old / ("data" if name == "bank" else "free")
            folder = root / name
            x, t, p = load_choices(data, folder / "tips", folder / "use", part)
            original = p["selected"]
            together = simultaneous(x, t, original)
            check(
                together == simultaneous(x[::-1], t[::-1], original[::-1])[::-1], "order dependence"
            )
            c1 = count(x, t, original)
            c2 = count(x, t, together)
            check(c2["collisions"] == 0, "introduced a collision")
            save(
                out / (name + "_" + part + ".json.gz"),
                dict(digest=signature(t), base=original, kept=together, before=c1, after=c2),
            )
            print(name, part, c1, c2, flush=True)


def assess(old, root, out):
    result = {}
    for name in ("bank", "free"):
        for part in ["test", "gs"] if name == "bank" else ["test"]:
            data = old / ("data" if name == "bank" else "free")
            folder = root / name
            x, t, p = load_choices(data, folder / "tips", folder / "use", part)
            key = name + "_" + part
            doc = read(out / (key + ".json.gz"))
            check(
                doc["digest"] == signature(t) and doc["base"] == p["selected"], "changed candidates"
            )
            y = labels(data, part, "targets")

            def guesses(k):
                return [r["spans"][j] for r, j in zip(t, doc[k], strict=True)]

            a = guesses("base")
            b = guesses("kept")
            hits = [v == w for v, w in zip(b, y, strict=True)]
            stat = metrics(b, y, range(len(x)))
            stat.update(
                before=doc["before"],
                after=doc["after"],
                blocked=sum(u != v for u, v in zip(a, b, strict=True)),
                paired=compare(hits, [v == w for v, w in zip(a, y, strict=True)], x),
            )
            if name == "bank":
                tasks = list(pairs(x, labels(data, part, "locations"), y))
                stat["both"] = sum(hits[i] and hits[j] for i, j in tasks)
            print(key, stat, flush=True)
            result[key] = stat
    write(out / "joint.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["apply", "assess"])
    for k in ("old", "root", "out"):
        p.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    fn = apply if opt.pop("command") == "apply" else assess
    fn(**opt)
