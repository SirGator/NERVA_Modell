"""One physical observation. The second presentation tests a symmetry assumption."""

from pathlib import Path
import argparse
import numpy as np
from capability_lab.experiment import check, read, save
from capability_lab.choice import call
from .active import interval
from .pairs import pairs, groups, fold, votes, gold
from .synapses import probe, learn, advantage
from .transfer import birds, lesson
from .evaluate import write, matched
from .drift import world, CONDITIONS, PERIODS

SEEDS = range(12561, 12593)
STRATEGIES = ("single", "echo", "opposite")
RULES = ("ordinary", "reset")


def twice(events, kind):
    check(kind in STRATEGIES, "invalid second event")
    out = []
    for bits, feedback in events:
        out.append([bits, feedback])
        if kind == "opposite" and feedback is not None:
            out.append([[1 - x for x in bits], 1 - feedback])
        else:
            out.append([bits, feedback if kind == "echo" else None])
    return out


def simulate(binary, seed):
    jobs = []
    names = []
    for cond in CONDITIONS:
        events = world(seed, cond)[0]
        for rule in RULES:
            for kind in STRATEGIES:
                jobs.append(dict(op="stream", memory=rule, events=twice(events, kind)))
                names.append(f"{cond}/{rule}-{kind}")
    return dict(zip(names, call(binary, "corroboration", jobs), strict=True))


def score_record(seed, saved):
    out = {}
    for c in CONDITIONS:
        events, labels, changed = world(seed, c)
        other = [i for i in range(4) if i not in changed]
        for m in RULES:
            for kind in STRATEGIES:
                k = f"{m}-{kind}"
                record = saved[f"{c}/{k}"]
                v = np.array(record["volts"], np.float32)
                w = np.array(record["weights"], np.float32).reshape(-1, 4, 2, 2)
                timeline = twice(events, kind)
                initial = np.full_like(w[:1], 0.5)
                before = np.concatenate([initial, w[:-1]])
                active = np.array([signals for signals, _ in timeline])
                expected = before[np.arange(len(active))[:, None], np.arange(4)[None, :], active, :]
                check(
                    np.array_equal(v[:, :4], expected)
                    and np.max(np.abs(v[:, 4] - expected.astype(float).sum(1))) < 1e-6,
                    "future observation",
                )
                no_feedback = [i for i, (_, val) in enumerate(timeline) if val is None]
                check(np.array_equal(before[no_feedback], w[no_feedback]), "unexpected teaching")
                if kind == "opposite":
                    check(
                        np.array_equal(w[1::2, :, 0], w[1::2, :, 1, ::-1]), "symmetry not preserved"
                    )
                a, b = v[::2, :, 0], v[::2, :, 1]
                h = np.where(a == b, 0.5, ((b > a) == np.array(labels)[:, None]).astype(float))
                for phase, (lo, hi) in PERIODS.items():
                    g = h[lo:hi]
                    for readout, idx in [("focus", changed), ("other", other), ("joint", 4)]:
                        out.setdefault(f"{c}/{phase}/{readout}", {})[k] = float(g[:, idx].mean())
    return out


def replay_lesson(signals):
    return [r for pair, y in signals for r in [[pair, y], [[[j, 1 - x] for j, x in pair], 1 - y]]]


def panel(binary, rows, labels, ids, n):
    predictions = {k: {} for k in STRATEGIES}
    records = []
    for f in range(5):
        keys = sorted(k for k in rows if fold(ids[k]) == f)
        train = sorted(set(rows) - set(keys))
        seq = list(lesson(rows[k] for k in train))
        jobs = [(n, s) for s in [seq, seq * 2, replay_lesson(seq)]]
        raw = learn(binary, jobs)
        w = raw[-1]["weights"]
        check(all(w[j] == w[j + 1][::-1] for j in range(0, n * 2, 2)), "unsymmetric")
        results = probe(binary, [(r["weights"], [rows[k] for k in keys]) for r in raw])
        records.append(dict(keys=keys, states=raw, output=results))
        for mode, record in zip(STRATEGIES, results, strict=True):
            predictions[mode].update(
                {k: int(advantage(p) > 0) for k, p in zip(keys, record["volts"], strict=True)}
            )
    return matched(
        sorted(rows), labels, ids, predictions, [("opposite", "single"), ("opposite", "echo")]
    ), records


def counterexample(binary):
    # Nine positives, one negative per ten. Report zero occurs in two
    # positive cases and the one negative case. One implies positive.
    events = [[[[0, 0]], 1]] * 2 + [[[[0, 0]], 0]] + [[[[0, 1]], 1]] * 7
    states = learn(binary, [(1, events), (1, replay_lesson(events))])
    out = probe(binary, [(s["weights"], [p for p, _ in events]) for s in states])
    hits = [
        sum((advantage(v) > 0) == y for v, (_, y) in zip(t["volts"], events, strict=True))
        for t in out
    ]
    check(hits == [9, 8], "asymmetric example")
    return hits


def run(binary, root, blue, out):
    d = out / "streams"
    d.mkdir()
    stats = []
    for seed in SEEDS:
        file = d / f"{seed}.json.gz"
        save(file, simulate(binary, seed))
        stats.append(score_record(seed, read(file)))
        print(seed, flush=True)
    s = {}
    indices = np.random.default_rng(12594).integers(0, len(stats), (4000, len(stats)))
    for k in stats[0]:
        rows = {key: [x[k][key] for x in stats] for key in stats[0][k]}
        s[k] = dict(
            values={a: float(np.mean(v)) for a, v in rows.items()},
            differences={
                a: interval(rows["reset-opposite"], v, indices)
                for a, v in rows.items()
                if a != "reset-opposite"
            },
        )
    write(out / "worlds.json", stats)
    write(out / "replay.json", s)
    b, y = birds(blue)
    reports = dict(asymmetric=counterexample(binary))
    for name, args in [
        ("birds", (b, y, {k: k for k in b}, 39)),
        ("text", (votes(root), gold(root), groups(pairs(root)), 164)),
    ]:
        reports[name], records = panel(binary, *args)
        save(out / (name + ".json.gz"), records)
    write(out / "panel.json", reports)
    print(s["changed/early/joint"]["differences"]["ordinary-single"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "blue", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
