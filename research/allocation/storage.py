"""Paired stream controls on a shared slow NERVA state and bounded fast contacts."""

import argparse
from hashlib import sha256
from pathlib import Path
import numpy as np
from capability_lab.choice import call
from capability_lab.experiment import check, rng, save, read, signature
from capability_lab.hierarchy import labels, partition as blocks
from corroboration.evaluate import write, read as load
from .features import encode, features
from .corpus import partition, strict, draw

SEEDS = range(12901, 12933)


def plan(policy, capacity=0, threshold=1.0):
    return dict(policy=policy, capacity=capacity, threshold=threshold)


def designs(sizes, policies, soft):
    yield "frozen", plan("frozen")
    yield "direct", plan("direct")
    for n in sizes:
        for policy in policies:
            yield f"{policy}-{n}", plan(policy, n)
        for policy in soft:
            yield f"{policy}-{n}-soft", plan(policy, n, 0.8)


def compare(binary, state, conditions, phases, restore_key):
    jobs = dict(conditions)
    request = dict(op="stream", state=state, plans=list(jobs.values()), phases=phases)
    (outputs,) = call(binary, "allocate", [request])
    sims = dict(zip(jobs, outputs, strict=True))
    probes = phases[-1]["probes"]
    prior = sims[restore_key]["image"]
    restore = dict(
        op="stream",
        state=state,
        plans=[jobs[restore_key]],
        prior=prior,
        phases=[dict(lessons=[], probes=probes[::-1])],
    )
    ((copy,),) = call(binary, "allocate", [restore])
    check(
        copy["image"] == prior
        and copy["frames"][0]["probes"][::-1] == sims[restore_key]["frames"][-1]["probes"],
        "read changed after restart",
    )
    return dict(plans=jobs, request=signature(request), reversed_restore=restore_key, results=sims)


def world(seed):
    a, b, u, v = blocks(seed)
    first = a + b
    pool = u + v
    rand = rng(seed, "allocation")
    rand.shuffle(pool)
    A, B = pool[:64], pool[64:]
    x, y = rand.sample(A, 16), rand.sample(B, 16)
    plain = [k for k in A if k not in x]
    focus = rand.sample(x, 8) + rand.sample(plain, 8)
    reinforce = focus * 2
    rand.shuffle(reinforce)
    revert, novel = rand.sample(x, 8), rand.sample(plain, 8)
    C = revert + novel
    rand.shuffle(C)
    rule = labels(seed, "rule")
    cue = [[k // 16, 16 + k % 16] for k in range(256)]
    task = dict(
        op="fit",
        rule="margin",
        inputs=32,
        outputs=2,
        save=True,
        lessons=[[cue[i], rule[i]] for i in first],
        rounds=[rand.sample(range(128), 128) for _ in range(8)],
        checkpoints=[8],
        probes=cue,
    )
    before = [r ^ int(k in x + y) for k, r in enumerate(rule)]
    after = [r ^ int(k in C) for k, r in enumerate(before)]
    groups = dict(
        initial=first,
        stable=[i for i in A if i not in C],
        old=[i for i in x if i not in revert],
        b=B,
        b_ex=y,
        c=C,
        revert=revert,
        novel=novel,
        all=list(range(256)),
    )
    both = [[row, row] for row in cue]
    phases = [
        dict(lessons=[[both[i], values[i]] for i in sample], probes=both)
        for values, sample in ((before, A + reinforce), (before, B), (after, C))
    ]
    return task, phases, dict(rule=rule, before=before, after=after, groups=groups)


def measures(sim, world):
    f = sim["frames"]
    a, b, c = [[r["choice"] for r in x["probes"]] for x in f]
    g = world["groups"]

    def rate(guess, key, target="after"):
        return sum(guess[i] == world[target][i] for i in g[key]) / len(g[key])

    m = {k: rate(c, k) for k in g}
    m.update(
        held_min=min(m["stable"], m["b"], m["c"]),
        ex_min=min(m["old"], m["b_ex"], m["c"]),
        old_a=rate(a, "old"),
        old_b=rate(b, "old"),
        b_b=rate(b, "b"),
        acquired=sum(a[i] == world["before"][i] for i in g["stable"] + g["c"]) / 64,
        lost=sum(a[i] == world["after"][i] != c[i] for i in g["stable"]),
        peak=max(t["used"] for t in f),
        used=f[-1]["used"],
        evicted=sum(t["costs"]["evicted"] for t in f),
        released=f[-1]["costs"]["restored"],
    )
    return m


def synthetic(binary, out):
    records = []
    folder = out / "trials"
    folder.mkdir()
    for seed in SEEDS:
        task, phases, meta = world(seed)
        (base,) = call(binary, "allocate", [task])
        pred = base["frames"][0]["mean"]
        correct = sum(y == k for y, k in zip(pred, meta["rule"], strict=True))
        conditions = dict(
            designs([8, 16, 24, 32, 64], ["selective", "always", "fifo", "locked"], ["selective"])
        )
        run = compare(binary, base["state"], conditions.items(), phases, "selective-24")
        rev = [*phases[:2], dict(lessons=phases[2]["lessons"][::-1], probes=phases[2]["probes"])]
        reverse = compare(
            binary,
            base["state"],
            [
                (k, v)
                for k, v in conditions.items()
                if k.startswith("selective-") and not k.endswith("-soft")
            ],
            rev,
            "selective-32",
        )
        save(folder / f"{seed}.json.gz", dict(base=base, world=meta, run=run, reverse=reverse))
        combined = {**run["results"], **{"rev-" + k: v for k, v in reverse["results"].items()}}
        metrics = {k: measures(v, meta) for k, v in combined.items()}
        need = sum(y != k for y, k in zip(pred, meta["after"], strict=True))
        for k, r in conditions.items():
            if r["policy"] != "direct" and r["threshold"] == 1:
                check(
                    256 * metrics[k]["all"] <= 256 - max(0, need - r["capacity"]),
                    "capacity violation",
                )
        records.append(dict(seed=seed, correct=correct, need=need, metrics=metrics))
        print(seed, correct, metrics["selective-24"]["all"], flush=True)
    stats = {}
    for name in records[0]["metrics"]:
        vals = [r["metrics"][name] for r in records]
        stats[name] = {k: float(np.mean([m[k] for m in vals])) for k in vals[0]}
        stats[name]["perfect"] = sum(m["all"] == 1 for m in vals)
    bootstrap = np.random.default_rng(12952).integers(0, len(records), (4000, len(records)))
    diffs = {}
    for alt in ["always-24", "fifo-24", "locked-24", "direct", "frozen"]:
        delta = np.array(
            [r["metrics"]["selective-24"]["all"] - r["metrics"][alt]["all"] for r in records]
        )
        diffs[alt] = dict(
            mean=float(delta.mean()),
            interval=np.quantile(delta[bootstrap].mean(axis=1), [0.025, 0.975]).tolist(),
            positive=int((delta > 0).sum()),
            negative=int((delta < 0).sum()),
        )
    write(out / "worlds.json", dict(records=records, summary=stats, paired=diffs))


def pairs(items, model):
    cues = encode(items, model["vocabulary"], model["mode"])
    channels = {}
    rows = []
    for q, cue in zip(items, cues, strict=True):
        key = []
        for x in sorted(features(q.text, "P")):
            j = int.from_bytes(sha256(x.encode()).digest()[:6], "big")
            check(channels.setdefault(j, x) == x, "sensory hash collision")
            key.append(j)
        check(0 < len(key) <= 2048 and len(cue) <= 2048, "invalid cue size")
        rows.append([cue, sorted(key)])
    return rows


def seen_ok(rows, truth):
    return [int(r["choice"] == t) for r, t in zip(rows, truth, strict=True)]


def diagnostic(ref, rows, y):
    correct = seen_ok(rows, y)
    base = seen_ok(ref, y)
    return dict(
        n=len(y),
        correct=sum(correct),
        gain=sum(r > b for r, b in zip(correct, base)),
        loss=sum(r < b for r, b in zip(correct, base)),
        exact=sum(r["exact"] is not None for r in rows),
        fires=sum(r["fired"] > 0 for r in rows),
        changed=sum(r["choice"] != v["choice"] for r, v in zip(rows, ref, strict=True)),
    )


def language(binary, root, blind, out):
    model = read(blind / "best.json.gz")
    saved = load(blind / "predictions.json")
    dev = sorted(strict(root, "validation"), key=lambda q: draw(q.key, 12951))
    test = strict(root)
    _, names, gold = partition(root, "validation", True)
    check(
        model["names"] == names and [q.key for q in test] == saved["strict"], "query or class order"
    )
    n = len(dev)
    items = dev + test
    probes = pairs(items, model)
    dyd = [gold[q.key] for q in dev]
    phases = [dict(lessons=list(zip(probes[:n], dyd, strict=True)), probes=probes)]
    conditions = designs([32, 128, 256, 512], ["selective", "always"], ["selective", "always"])
    run = compare(binary, model["state"], conditions, phases, "selective-256")
    save(out / "second.json.gz", dict(keys=[q.key for q in items], **run))
    run = read(out / "second.json.gz")
    frames = {k: v["frames"][0] for k, v in run["results"].items()}
    ref = frames["frozen"]["probes"]
    check(
        [r["choice"] for r in ref[n:]] == [saved["predictions"]["best"][q.key] for q in test],
        "first-stage test drift",
    )
    _, labels, truth = partition(root, "test", True)
    check(names == labels, "different classes")
    targets = [truth[q.key] for q in test]
    summary = {}
    for k, f in frames.items():
        p = f["probes"]
        summary[k] = dict(
            dev=diagnostic(ref[:n], p[:n], dyd),
            test=diagnostic(ref[n:], p[n:], targets),
            before=sum(seen_ok(f["before"], dyd)),
            used=f["used"],
            costs=f["costs"],
        )
        print(k, summary[k]["dev"]["correct"], summary[k]["test"]["correct"], f["used"])
    write(
        out / "german.json",
        dict(summary=summary, distinct=len({tuple(key) for _, key in probes}), n=len(probes)),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", choices=["synthetic", "language"])
    for arg in ("binary", "out"):
        p.add_argument(arg, type=Path)
    p.add_argument("--root", type=Path)
    p.add_argument("--blind", type=Path)
    args = p.parse_args()
    if args.task == "synthetic":
        synthetic(args.binary, args.out)
    else:
        language(args.binary, args.root, args.blind, args.out)
