"""Three article folds for training signals. Hold the original deployment rule fixed."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load
from event_memory.network import load_net
from event_memory.trial import SCALE
from response_memory.verify import scaled
from revision_memory.ask import readout
from revision_memory.course import fit, correct, predict, sets, digest
from revision_memory.decision import evidence, switch
from revision_memory.extract import suggest
from revision_memory.policy import verify
from .corpus import inputs, OLD, NEW


def policies(old, extra):
    policy = load(old / "paragraph/use/policy.json")
    strategy = load(extra / "strategy.json")
    check(
        policy["choice"] == "full"
        and strategy["choice"] == "useful"
        and signature(policy) == strategy["base"],
        "requires the fixed revision policy",
    )
    return policy, strategy


def pack(tips, full, base, extra, cut):
    check(len(tips["spans"]) == len(full), "incorrect rank count")
    j = switch(full, cut)
    raw = [scaled(v) for v in full]
    raw[0] += cut
    others = [v for i, v in enumerate(raw) if i != j]
    gap = raw[j] - max(others) if others else 2**192
    check(gap >= 0, "wrong adjusted maximum")
    return dict(
        pick=j,
        full=full,
        evidence=evidence(base),
        useful=evidence(extra),
        lead=gap,
        gap=round(tips["gaps"][1] * SCALE) if others else 2**192,
    )


def run_three(binary, nets, x, t, cut):
    scores = [predict(binary, net, x, t) for net in nets]
    return [pack(*args, cut) for args in zip(t, *scores, strict=True)]


def frozen(old, extra):
    p, s = policies(old, extra)
    a = load_net(extra, "useful")
    check(a["criterion"] == "first_or_absent" and signature(a) == s["net"], "unexpected judge")
    return [readout(old / "paragraph", p, k) for k in ("full", "evidence")] + [a]


def crossfit(binary, x, t, y, cut):
    articles = sorted({v["article"] for v in x}, key=lambda a: signature([22001, a]))
    folds = {a: i % 3 for i, a in enumerate(articles)}
    check(len(folds) == 130, "article split changed")
    result = [None] * len(x)
    audit = []
    for f in range(3):
        ii = [i for i, q in enumerate(x) if folds[q["article"]] != f]
        jj = [i for i, q in enumerate(x) if folds[q["article"]] == f]
        check(
            not {x[i]["article"] for i in ii}.intersection(x[j]["article"] for j in jj),
            "reader leaked held-out article",
        )

        def subset(ids):
            return ([x[i] for i in ids], [t[i] for i in ids], [y[i] for i in ids])

        easy = [i for i in ii if not y[i]["present"] or 0 in correct("paragraph", x[i], t[i], y[i])]
        nets = [
            fit(binary, "paragraph", *subset(ids), mode)
            for mode, ids in [("full", ii), ("evidence", ii), ("evidence", easy)]
        ]
        for j, s in zip(jj, run_three(binary, nets, *subset(jj)[:2], cut), strict=True):
            check(result[j] is None, "duplicate cross-fit")
            result[j] = s
        audit.append(
            dict(
                fold=f,
                articles=sorted(k for k in folds if folds[k] == f),
                train=len(ii),
                held=len(jj),
                ids=digest([x[j] for j in jj]),
                nets=[signature(v) for v in nets],
            )
        )
        print("fold", f, len(ii), len(easy), len(jj), flush=True)
    check(all(result), "incomplete cross-fit")
    return result, audit


def rows_for_text(binary, old, extra, x):
    policy, _ = policies(old, extra)
    tips = suggest(binary, load_net(old / "extract", "extract"), x)
    return tips, run_three(binary, frozen(old, extra), x, tips, policy["boundary"])


def prepare(binary, old, extra, data, part, out):
    policy, strategy = policies(old, extra)
    f = old / "paragraph"
    audit = []
    if part == "second":
        x, t, y = sets("paragraph", old / "data", f / "tips", "second", True)
        rows, audit = crossfit(binary, x, t, y, policy["boundary"])
    elif part in OLD:
        x, t, _, s, m = verify(old / "data", f / "tips", f / "net", part)
        aux = read(extra / (part + "_signals.json.gz"))
        check(
            m == policy["models"] == aux["models"]
            and aux["net"] == strategy["net"]
            and aux["tips"] == signature(t)
            and aux["digest"] == digest(x),
            "prior mismatch",
        )
        rows = [
            pack(*a, policy["boundary"])
            for a in zip(t, s["full"], s["evidence"], aux["extra"], strict=True)
        ]
        if part == "test":
            expected = read(f / "use/test_choices.json.gz")["choices"]
            check([v["pick"] for v in rows] == expected["selected"], "ranking changed")
            check(
                [v["pick"] if v["evidence"] >= policy["evidence"]["boundary"] else -1 for v in rows]
                == expected["evidence"],
                "baseline changed",
            )
            limit = strategy["stats"]["useful"]["best"]["boundary"]
            check(
                [v["pick"] if v["useful"] >= limit else -1 for v in rows]
                == read(extra / "actions.json.gz")["choices"]["useful_best"],
                "selective reader changed",
            )
    else:
        x = inputs(old, data, part)
        t, rows = rows_for_text(binary, old, extra, x)
    check(len(t) == len(rows) == len(x), "partial reader output")
    print(part, len(x), sum(v["pick"] != 0 for v in rows), flush=True)
    save(
        out / (part + "_read.json.gz"),
        dict(
            digest=digest(x),
            policy=signature(policy),
            strategy=signature(strategy),
            tips=t,
            rows=rows,
            audit=audit,
        ),
    )


def restore(old, extra, data, part, folder):
    p, s = policies(old, extra)
    x = inputs(old, data, part)
    obj = read(folder / (part + "_read.json.gz"))
    check(
        obj["digest"] == digest(x)
        and obj["policy"] == signature(p)
        and obj["strategy"] == signature(s),
        "different inputs or policies",
    )
    return x, obj["tips"], obj["rows"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "old", "extra", "data", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("parts", nargs="+", choices=OLD + NEW + tuple(k + "_train" for k in NEW))
    args = p.parse_args()
    for part in args.parts:
        prepare(args.binary, args.old, args.extra, args.data, part, args.out)
