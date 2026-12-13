"""Exploratory study with the same frozen candidates and an additional native readout."""

import argparse
from pathlib import Path
from collections import defaultdict
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from event_memory.network import save_net, load_net
from .course import sets, fit, correct, predict, digest
from .policy import verify, resolve, margin
from .decision import evidence
from .passages import answers
from .assessment import materialize, summarize, load_choices

MODES = ("gap", "evidence", "useful", "sum")
LEVELS = {"quarter": (1, 4, 0), "half": (1, 2, 0), "main": (3, 4, 0), "adjusted": (3, 4, 1)}


def train(binary, root, tips, out):
    x, t, y = sets("paragraph", root, tips, "second", True)
    items = []
    candidates = []
    examples = []
    for q, r, a in zip(x, t, y, strict=True):
        if not a["present"] or 0 in correct("paragraph", q, r, a):
            items.append(q)
            candidates.append(r)
            examples.append(a)
    print("positive", sum(v["present"] for v in examples), flush=True)
    net = fit(binary, "paragraph", items, candidates, examples, "evidence")
    net["criterion"] = "first_or_absent"
    save_net(out, "useful", net)


def signals(tips, base, extra):
    gap = list(map(margin, tips))
    a = list(map(evidence, base))
    b = list(map(evidence, extra))
    return dict(gap=gap, evidence=a, useful=b, sum=[u + v for u, v in zip(a, b, strict=True)])


def propose(binary, root, tips, model, extra, part, out):
    x, t, _, s, meta = verify(root, tips, model, part)
    net = load_net(extra, "useful")
    check(net["criterion"] == "first_or_absent", "wrong evidence task")
    extra_scores = predict(binary, net, x, t)
    save(
        out / (part + "_signals.json.gz"),
        dict(
            digest=digest(x),
            tips=signature(t),
            models=meta,
            net=signature(net),
            extra=extra_scores,
            values=signals(t, s["evidence"], extra_scores),
        ),
    )
    print("signals", part, len(x), flush=True)


def fit_boundaries(values, positive, hit):
    n = sum(positive)
    m = len(positive) - n
    check(n and m, "both classes required")
    grouped = defaultdict(list)
    for v, p, h in zip(values, positive, hit, strict=True):
        grouped[v].append((p, h))
    pos = neg = correct_count = 0
    best = dict(boundary=max(grouped) + 1, emitted=0, numerator=0, hits=0, false=0)
    needs = {k: (u * (n + add) + v - 1) // v for k, (u, v, add) in LEVELS.items()}
    quota = {}
    for v, cases in sorted(grouped.items(), reverse=True):
        for p, h in cases:
            pos += p
            neg += not p
            correct_count += p and h
        entry = dict(
            boundary=v,
            emitted=pos + neg,
            numerator=m * correct_count - n * neg,
            hits=correct_count,
            false=neg,
        )
        if entry["numerator"] > best["numerator"]:
            best = entry
        for k, r in needs.items():
            if k not in quota and pos >= r:
                quota[k] = dict(**entry, accepted=pos, required=r)
    check(len(quota) == len(needs), "too few positive cases")
    return dict(quota=quota, best=best)


def calibrate(root, tips, model, policy, out):
    x, t, y, s, meta = verify(root, tips, model, "cal", True)
    decision = load(policy / "policy.json")
    doc = read(out / "cal_signals.json.gz")
    check(
        meta == decision["models"] == doc["models"]
        and doc["tips"] == signature(t)
        and doc["digest"] == digest(x),
        "wrong calibration",
    )
    idx = resolve(s, t, decision)["selected"]
    hits = [j in correct("paragraph", q, u, a) for j, q, u, a in zip(idx, x, t, y, strict=True)]
    positive = [a["present"] for a in y]
    stats = {k: fit_boundaries(doc["values"][k], positive, hits) for k in MODES}
    for k in ("gap", "evidence"):
        check(stats[k]["quota"]["main"]["boundary"] == decision[k]["boundary"], "quota changed")
    name = max(MODES, key=lambda k: (stats[k]["best"]["numerator"], -stats[k]["best"]["emitted"]))
    write(
        out / "strategy.json",
        dict(choice=name, stats=stats, net=doc["net"], base=signature(decision)),
    )
    print("choice", name, stats[name]["best"], flush=True)


def choose_all(strategy, values):
    choices = {}
    for k in MODES:
        stats = strategy["stats"][k]
        for tag, item in {"best": stats["best"], **stats["quota"]}.items():
            choices[k + "_" + tag] = [v >= item["boundary"] for v in values[k]]
    return choices


def decide(root, tips, policy, out):
    x, t, picks = load_choices(root, tips, policy, "test")
    info = load(out / "strategy.json")
    doc = read(out / "test_signals.json.gz")
    check(
        doc["net"] == info["net"]
        and doc["digest"] == digest(x)
        and doc["tips"] == signature(t)
        and info["base"] == signature(load(policy / "policy.json")),
        "wrong strategy",
    )
    masks = choose_all(info, doc["values"])
    choices = {
        k: [i if ok else -1 for i, ok in zip(picks["selected"], mask, strict=True)]
        for k, mask in masks.items()
    }
    for k in ("gap", "evidence"):
        check(choices[k + "_main"] == picks[k], "original policy mismatch")
    save(
        out / "actions.json.gz",
        dict(choices=choices, digest=digest(x), tips=signature(t), strategy=signature(info)),
    )


def assess(root, tips, policy, raw, out):
    x, t, _ = load_choices(root, tips, policy, "test")
    doc = read(out / "actions.json.gz")
    info = load(out / "strategy.json")
    check(
        doc["digest"] == digest(x)
        and doc["tips"] == signature(t)
        and doc["strategy"] == signature(info),
        "changed input",
    )
    y = answers(root, "test", x, raw)
    tag = info["choice"] + "_best"
    result = {}
    for k, idx in doc["choices"].items():
        texts = materialize(x, t, idx)
        stat = summarize(texts, y)
        stat["precision"] = stat["answerable"]["exact"] / max(1, stat["total"]["answered"])
        stat["strict"] = (
            stat["answerable"]["exact"]
            + stat["unanswerable"]["n"]
            - stat["unanswerable"]["answered"]
        )
        result[k] = stat
        if k == tag:
            write(
                out / "selective_answers.json",
                {q["key"]: p or "" for q, p in zip(x, texts, strict=True)},
            )
            print(k, stat, flush=True)
    write(out / "selective.json", dict(choice=tag, stats=result))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (train, "binary root tips out"),
        (propose, "binary root tips model extra part out"),
        (calibrate, "root tips model policy out"),
        (decide, "root tips policy out"),
        (assess, "root tips policy raw out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=str if k == "part" else Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
