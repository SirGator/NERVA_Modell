"""Persist corrections only after active observations. Test with every witness removed."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, rng, read, save
from capability_lab.choice import collect, call, decode_record, selection, exceptions, task
from capability_lab.hierarchy import digits, partition
from .active import ask, phase, target, observe, interval
from .synapses import learn
from .panel import dialogue
from .evaluate import write

SEEDS = range(12601, 12633)
TRIALS = ("silent", "late", "all", "late3", "all3")


def observations(binary, mask, prior, w, observe_one, shuffle):
    keys = [i for i, b in enumerate(mask) if b]
    shuffle.shuffle(keys)
    available = {k: list(range(8)) for k in keys}
    calls = []

    def fetch(k, j):
        bit = observe_one(k, j)
        calls.append([k, j, bit])
        return bit

    choices = dialogue(binary, keys, available, w, fetch)
    revise = [[digits(k), r["bit"]] for k, r in choices.items() if prior[k] != r["bit"]]
    check(sum(v["requests"] for v in choices.values()) == len(calls), "bill differs")
    return dict(
        observed=calls, decisions=[[k, r["bit"]] for k, r in choices.items()], review=revise
    )


def actions(binary, seed, side, prior, mask, w, echo):
    def witness(k, j):
        return observe(seed, side, {k: [j]}, "echo" if echo else "selected")[0][0][1]

    return observations(binary, mask, prior, w, witness, rng(seed, "revisit"))


def loop(binary, seed, initial, mask, fit):
    prior = decode_record(seed, initial)["inhibited"].tolist()
    named = [(0, False), (1, False), (0, True)]
    plans = [actions(binary, seed, side, prior, mask, fit["weights"], echo) for side, echo in named]
    requests = [dict(task(seed), review=p["review"]) for p in plans]
    sims = call(binary, "hierarchy", requests)
    outputs = []
    for plan, sim in zip(plans, sims, strict=True):
        review = sim.pop("review")
        check(
            sim == initial["simulation"] and review["silent"] == sim["states"][-1],
            "training path changed",
        )
        currents = [[row[:4] for row in review[name]["volts"]] for name in TRIALS]
        spikes = call(binary, "relay", currents)
        backwards = call(binary, "relay", [x[::-1] for x in currents])
        for (coupled, _), (back, _) in zip(spikes, backwards, strict=True):
            check(coupled == back[::-1], "order-sensitive readout")
        check(spikes[0] == initial["spikes"], "memory loss in silence")
        outputs.append(dict(plan=plan, states=review, motor=[z[0] for z in spikes]))
    return dict(initial=initial, mask=mask, trust=fit, arms=outputs)


def statistics(seed, world):
    initial = world["initial"]
    prior = decode_record(seed, initial)["inhibited"]
    old = initial["simulation"]["states"][-1]
    a, b, u, v = partition(seed)
    disputed = exceptions(seed)
    stable = sorted(set(a + b) - set(disputed))
    rows = []
    for side in range(2):
        label, valid = target(seed, side)
        mistakes = sorted(set(disputed) - set(valid))
        rec = world["arms"][side]
        plan = rec["plan"]
        decide = prior.copy()
        for k, bit in plan["decisions"]:
            decide[k] = bit
        metrics = {}

        def score(key, p):
            h = np.array(p) == label
            metrics[key] = dict(
                overall=float(h.mean()),
                disputed=float(h[disputed].mean()),
                confirmed=float(h[valid].mean()),
                revised=float(h[mistakes].mean()),
                stable=float(h[stable].mean()),
                transfer=float(h[u + v].mean()),
                different=int(sum(p != prior)),
                same_goal=int(sum(p == decide)),
                silent=int(sum(p < 0)),
            )

        score("live", decide)
        for k, x in zip(TRIALS, rec["motor"], strict=True):
            state = rec["states"][k]
            check(state["active"] == old["active"], "new internal firing pattern")
            if k.startswith("late"):
                check(
                    np.array_equal(
                        np.array(old["volts"])[:, [0, 1, 4, 5]],
                        np.array(state["volts"])[:, [0, 1, 4, 5]],
                    ),
                    "spilled into other channels",
                )
            score(k, selection(x))
            metrics[k]["inner_changes"] = int(state["inner"] != old["inner"])
        score("echo", selection(world["arms"][2]["motor"][1]))
        rows.append(
            dict(
                calls=len(plan["observed"]),
                episodes=len(plan["decisions"]),
                written=len(plan["review"]),
                measurements=metrics,
            )
        )
    return rows


def report(rows):
    flat = [q for pair in rows for q in pair]
    budget = {k: sum(r[k] for r in flat) for k in ("calls", "episodes", "written")}
    m = [r["measurements"] for r in flat]
    mean = {k: {mtr: float(np.mean([x[k][mtr] for x in m])) for mtr in v} for k, v in m[0].items()}
    idx = np.random.default_rng(12641).integers(0, len(rows), (4000, len(rows)))
    results = {}
    for new, base in [
        ("late", "silent"),
        ("late", "live"),
        ("late", "echo"),
        ("late", "all"),
        ("late3", "all3"),
        ("late3", "late"),
    ]:

        def column(k, j):
            return [sum(r["measurements"][k][j] for r in pair) * 0.5 for pair in rows]

        results[f"{new}-{base}"] = {
            j: interval(column(new, j), column(base, j), idx)
            for j in ["disputed", "overall", "transfer", "confirmed", "revised"]
        }
    return dict(budget=budget, worlds=len(rows), scores=mean, vs=results)


def run(binary, out):
    d = out / "returns"
    d.mkdir()
    initial = collect(binary, SEEDS)
    masks = ask(binary, initial, SEEDS)
    states = learn(binary, [(8, phase(seed)[1]) for seed in SEEDS])
    rows = []
    for seed, mask, state in zip(SEEDS, masks, states, strict=True):
        path = d / f"{seed}.json.gz"
        save(path, loop(binary, seed, initial[str(seed)], mask, state))
        rows.append(statistics(seed, read(path)))
        print(seed, flush=True)
    s = report(rows)
    write(out / "worlds.json", rows)
    write(out / "return.json", s)
    print(s["vs"]["late-silent"]["disputed"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
