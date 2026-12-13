"""What makes a low-data ranking unreliable? Match the same people and vary orientation."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import statistics
from capability_lab.experiment import check
from .pairs import pairs, groups, fold, votes, gold
from .synapses import learn
from .panel import dialogue
from .transfer import birds, lesson
from .evaluate import write

SEEDS = range(12701, 12713)


def apply(binary, keys, signals, w, counts):
    people = {k: dict(signals[k]) for k in keys}
    available = {k: list(d) for k, d in people.items()}
    trained = {k: [i for i in v if min(counts[i]) >= 3] for k, v in available.items()}
    use = [k for k in keys if len(trained[k]) >= 3]
    plain = []
    for i in range(len(counts)):
        a, b = w[2 * i : 2 * i + 2]
        plain.extend([a, b] if a[1] <= b[1] else [b, a])

    def poll(k, j):
        return people[k][j]

    out = {}
    for name, p in (("current", w), ("no_flip", plain)):
        out[name] = dialogue(binary, keys, available, p, poll)
    fallback = dialogue(binary, use, trained, w, poll) if use else {}
    for k in keys:
        if k not in fallback:
            v = list(people[k].values())
            fallback[k] = dict(bit=int(2 * sum(v) > len(v)), requests=len(v))
    out["guard"] = fallback
    return out, len(keys) - len(use)


def trial(binary, signals, n, group, target, seed, size):
    rec = {k: dict(hits=0, cost=0) for k in ("current", "no_flip", "guard")}
    switched = 0
    cases = []
    jobs = []
    for f in range(5):
        allowed = sorted(
            (k for k in signals if fold(group[k]) != f),
            key=lambda k: sha256(f"{seed}:{k}".encode()).hexdigest(),
        )
        train = allowed[:size]
        check(len(train) == size, "not enough observations")
        test = sorted(set(signals) - set(allowed))
        seq = list(lesson(signals[k] for k in train))
        jobs.append((n, seq))
        cases.append(test)
    states = learn(binary, jobs)
    for keys, state in zip(cases, states, strict=True):
        counts = [[sum(state["pair_counts"][4 * i + 2 * j]) for j in (0, 1)] for i in range(n)]
        response, back = apply(binary, keys, signals, state["weights"], counts)
        switched += back
        for arm, choices in response.items():
            check(len(choices) == len(keys), "lost choice")
            rec[arm]["hits"] += sum(x["bit"] == target[k] for k, x in choices.items())
            rec[arm]["cost"] += sum(x["requests"] for x in choices.values())
    rec["guard"]["fallback"] = switched
    return rec


def run(binary, root, blue, out):
    d, y = birds(blue)
    rows = {}
    report = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for dataset, args in [
            ("text", (votes(root), 164, groups(pairs(root)), gold(root))),
            ("birds", (d, 39, {k: k for k in d}, y)),
        ]:
            for n in (4, 16, 64, 256) if dataset == "text" else (4, 16, 64):
                key = f"{dataset}-{n}"
                records = list(pool.map(lambda seed: trial(binary, *args, seed, n), SEEDS))
                rows[key] = records
                r = report[key] = {}
                for variant in records[0]:
                    r[variant] = {}
                    for mtr in records[0][variant]:
                        vals = [r[variant][mtr] for r in records]
                        r[variant][mtr] = dict(
                            mean=statistics.mean(vals), low=min(vals), high=max(vals)
                        )
                print(key, r["guard"]["hits"], flush=True)
    write(out / "cold.json", report)
    write(out / "details.json", rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "blue", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
