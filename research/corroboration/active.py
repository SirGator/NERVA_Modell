"""Intervene on information and on observation cost in the learned two-stage circuit."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, rng, dump, read, save
from capability_lab.choice import collect, decode_record, exceptions, call
from capability_lab.hierarchy import labels, partition
from .synapses import learn, probe, estimate, contrast

SEEDS = range(12451, 12483)
RATES = [0.97, 0.91, 0.80, 0.69, 0.60, 0.48, 0.37, 0.28]
ARMS = (
    "selected",
    "random_sources",
    "random_items",
    "repeat",
    "all_sources",
    "ordinary",
    "echo",
    "invert",
)
BASE = ("inhibited", "lower", "mixed")


def phase(seed):
    rates = RATES.copy()
    rng(seed, "reliability").shuffle(rates)
    draw = rng(seed, "past")
    lessons = []
    for _ in range(64):
        outcome = draw.randrange(2)
        lessons.append(
            [[[j, outcome ^ int(draw.random() >= p)] for j, p in enumerate(rates)], outcome]
        )
    return rates, lessons


def select(seed, mask, weights, arm):
    # This function has no access to the labels or to the new reports.
    check(arm in ARMS, "unknown intervention")
    focus = [i for i, v in enumerate(mask) if v]
    if arm == "random_items":
        focus = sorted(rng(seed, "random-items").sample(range(len(mask)), len(focus)))
    ranked = contrast(weights)
    draw = rng(seed, "random-sensors")
    out = {}
    for i in focus:
        sources = ranked[:2]
        if arm == "random_sources":
            sources = draw.sample(ranked, 2)
        elif arm == "all_sources":
            sources = ranked
        elif arm == "repeat":
            sources = ranked[:1] * 2
        out[i] = sources
    return out


def target(seed, side):
    y = labels(seed, "rule")
    revisions = exceptions(seed)
    valid = set(rng(seed, "valid").sample(revisions, 8))
    if side:
        valid = set(revisions) - valid
    check(len(valid) == 8, "unbalanced")
    return [int(bit) ^ int(i in valid) for i, bit in enumerate(y)], sorted(valid)


def observe(seed, side, asked, arm):
    # Paired counterfactuals share sensor noise. Only the environment can read y.
    y, _ = target(seed, side)
    rates, _ = phase(seed)
    teacher = labels(seed, "rule")
    for i in exceptions(seed):
        teacher[i] ^= 1
    out = []
    for i, queries in asked.items():
        reports = []
        for j in queries:
            value = y[i] ^ int(rng(seed, f"channel-{i}-{j}").random() >= rates[j])
            if arm == "echo":
                value = teacher[i]
            if arm == "invert":
                value = 1 - value
            reports.append([j, value])
        out.append(reports)
    return out


def ask(binary, records, seeds):
    inputs = [
        [v[:4] for v in records[str(seed)]["simulation"]["states"][1]["volts"]] for seed in seeds
    ]
    masks = call(binary, "corroboration", [dict(op="conflict", measurements=v) for v in inputs])
    back = call(
        binary, "corroboration", [dict(op="conflict", measurements=v[::-1]) for v in inputs]
    )
    for m, b, v in zip(masks, back, inputs, strict=True):
        check(m == b[::-1] and any(m), "order-dependent or empty requests")

        def direction(a, b):
            d = np.float32(a) - np.float32(b)
            return int(d >= np.float32(1e-5)) - int(-d >= np.float32(1e-5))

        check(
            m == [direction(a, b) * direction(c, d) == -1 for a, b, c, d in v],
            "incorrect conflict detector",
        )
    return masks


def experiment(binary, seeds):
    records = collect(binary, seeds)
    masks = ask(binary, records, seeds)
    requests = [(8, phase(seed)[1]) for seed in seeds]
    calibrated = learn(binary, requests)
    native = learn(binary, requests, False)
    for seed, mask, main, ordinary in zip(seeds, masks, calibrated, native, strict=True):
        r = records[str(seed)]
        r.update(mask=mask, calibrated=main, native=ordinary, worlds=[])
        # Probe schedules are fixed before either environment is read.
        plans = {
            arm: select(seed, mask, (ordinary if arm == "ordinary" else main)["weights"], arm)
            for arm in ARMS
        }
        for side in range(2):
            trials = []
            for arm, plan in plans.items():
                w = (ordinary if arm == "ordinary" else main)["weights"]
                trials.append((w, observe(seed, side, plan, arm)))
            outputs = probe(binary, trials)
            reverse = probe(binary, [(w, x[::-1]) for w, x in trials])
            row = {}
            for arm, (w, reports), res, other in zip(ARMS, trials, outputs, reverse, strict=True):
                check(res["volts"] == other["volts"][::-1], "order-sensitive decision")
                row[arm] = dict(items=list(plans[arm]), reports=reports, readout=res)
            r["worlds"].append(row)
    return records


def decode(seed, item, side):
    prior = decode_record(seed, item)
    y, valid = target(seed, side)
    revisions = exceptions(seed)
    mistakes = sorted(set(revisions) - set(valid))
    a, b, u, v = partition(seed)
    stable = sorted(set(a + b) - set(revisions))
    answers = {k: prior[k].tolist() for k in BASE}
    calls = {k: 0 for k in BASE}
    distinct = {k: 0 for k in BASE}
    for arm in ARMS:
        row = item["worlds"][side][arm]
        weights = (item["native"] if arm == "ordinary" else item["calibrated"])["weights"]
        plan = select(seed, item["mask"], weights, arm)
        check(
            row["items"] == list(plan) and observe(seed, side, plan, arm) == row["reports"],
            "wrong information",
        )
        p = answers["inhibited"].copy()
        default = [p[i] for i in plan]
        for i, k in zip(plan, estimate(row["readout"]["volts"], default), strict=True):
            p[i] = k
        answers[arm] = p
        calls[arm] = sum(map(len, row["reports"]))
        distinct[arm] = row["readout"]["arrivals"]
    stats = {}
    for key, p in answers.items():
        hit = np.array(p) == y
        stats[key] = dict(
            all=float(hit.mean()),
            disputed=float(hit[revisions].mean()),
            exceptions=float(hit[valid].mean()),
            mistakes=float(hit[mistakes].mean()),
            stable=float(hit[stable].mean()),
            transfer=float(hit[u + v].mean()),
            calls=calls[key],
            distinct=distinct[key],
            miss=int(np.sum(np.array(p) < 0)),
        )
    return stats, answers


def interval(a, b, indices):
    d = np.array(a) - np.array(b)
    return dict(
        mean=float(d.mean()),
        interval=np.quantile(d[indices].mean(1), [0.025, 0.975]).tolist(),
        positive=int(np.sum(d > 0)),
        negative=int(np.sum(d < 0)),
    )


def score(records, seeds):
    pairs = []
    asked = found = 0
    proofs = []
    for seed in seeds:
        r = records[str(seed)]
        (p, one), (q, two) = [decode(seed, r, side) for side in range(2)]
        questions = sum(r["mask"])
        found_here = sum(r["mask"][i] for i in exceptions(seed))
        found += found_here
        asked += questions
        check(all(one[k] == two[k] for k in (*BASE, "echo")), "unseen labels used")
        for arm in (*BASE, *ARMS):
            a = p[arm]["disputed"] + q[arm]["disputed"]
            separated = 0
            if arm in ARMS:
                left, right = [w[arm] for w in r["worlds"]]
                check(left["items"] == right["items"], "changed observation set")
                separated = sum(
                    i in exceptions(seed) and x != y
                    for i, x, y in zip(
                        left["items"], left["reports"], right["reports"], strict=True
                    )
                )
            check(int(a * 16) <= 16 + separated, "paired information bound")
            if arm == "selected":
                proofs.append([int(a * 16), 16, separated])
        pairs.append({arm: {k: (x + q[arm][k]) / 2 for k, x in d.items()} for arm, d in p.items()})

    def values(arm, k):
        return [s[arm][k] for s in pairs]

    metrics = {arm: {k: float(np.mean(values(arm, k))) for k in v} for arm, v in pairs[0].items()}
    rngs = np.random.default_rng(12484).integers(0, len(pairs), (4000, len(pairs)))
    vs = {
        arm: {
            k: interval(values("selected", k), values(arm, k), rngs)
            for k in ["disputed", "all", "mistakes", "exceptions"]
        }
        for arm in metrics
        if arm != "selected"
    }
    return dict(
        worlds=len(pairs),
        requested=asked,
        changed_requested=found,
        metrics=metrics,
        vs=vs,
        checks=proofs,
    )


def run(binary, out):
    saved = out / "events.json.gz"
    save(saved, experiment(binary, SEEDS))
    report = score(read(saved), SEEDS)
    with (out / "active.json").open("xb") as f:
        f.write(dump(report))
    print(report["vs"]["inhibited"]["disputed"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
