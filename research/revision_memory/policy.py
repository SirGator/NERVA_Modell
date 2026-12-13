"""Choose on calibration and write label-free test decisions, in separate invocations."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from event_memory.trial import SCALE
from .course import sets, digest, correct, RANKERS, parts
from .decision import choose, rule, accept_boundary, evidence


def verify(root, tips, model, part, training=False):
    reviews = read(model / (part + "_reviews.json.gz"))
    meta = load(model / "models.json")
    source = meta["source"]
    x, t, y = sets(source, root, tips, part, training)
    check(
        reviews["digest"] == digest(x)
        and reviews["tips"] == signature(t)
        and reviews["models"] == meta,
        "wrong reviews",
    )
    scores = reviews["scores"]
    check(set(scores) == set(meta["nets"]), "missing scores")
    for mode, rows in scores.items():
        check(
            len(rows) == len(x)
            and all(
                len(r) == (2 if mode == "evidence" else len(s["spans"]))
                for r, s in zip(rows, t, strict=True)
            ),
            "bad score matrix",
        )
    return x, t, y, scores, meta


def margin(t):
    return int(round(t["gaps"][1] * SCALE)) if len(t["gaps"]) >= 2 else 1 << 192


def calibrate(root, tips, model, out):
    x, t, y, s, meta = verify(root, tips, model, "cal", True)
    targets = [correct(meta["source"], q, c, a) for q, c, a in zip(x, t, y, strict=True)]
    decision = choose(s, targets)
    decision.update(n=len(x), models=meta, inputs=digest(x))
    if "evidence" in s:
        positive = [a["present"] for a in y]
        decision["evidence"] = accept_boundary([evidence(r) for r in s["evidence"]], positive)
        decision["gap"] = accept_boundary(list(map(margin, t)), positive)
    for k, v in decision["stats"].items():
        print(k, v["direct"]["hits"], v["selected"], flush=True)
    print("choice", decision["choice"], "total", len(x), decision.get("evidence"), flush=True)
    write(out / "policy.json", decision)


def resolve(scores, t, policy):
    name = policy["choice"]
    selected = rule(scores, name, policy["boundary"])
    choices = {"first": [0] * len(selected)}
    for k in RANKERS:
        choices[k] = rule(scores, k, 0)
        choices[k + "_cal"] = rule(scores, k, policy["stats"][k]["selected"]["boundary"])
    choices["selected"] = selected
    if "evidence" in policy:
        choices["silent"] = [-1] * len(selected)
        for k, values in (
            ("evidence", list(map(evidence, scores["evidence"]))),
            ("gap", list(map(margin, t))),
        ):
            choices[k] = [
                i if v >= policy[k]["boundary"] else -1
                for i, v in zip(selected, values, strict=True)
            ]
    return choices


def decide(root, tips, model, policy, part, out):
    p = load(policy / "policy.json")
    check(part in parts(p["models"]["source"]) and part != "cal", "wrong evaluation")
    x, t, _, s, meta = verify(root, tips, model, part)
    check(meta == p["models"], "model changed")
    choices = resolve(s, t, p)
    save(
        out / (part + "_choices.json.gz"),
        dict(digest=digest(x), tips=signature(t), policy=signature(p), choices=choices),
    )
    print("sealed", part, len(x), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (calibrate, "root tips model out"),
        (decide, "root tips model policy part out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=str if k == "part" else Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
