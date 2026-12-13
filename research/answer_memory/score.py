"""Join the frozen outputs to sentence labels, baselines and masked ratings."""

import argparse
from pathlib import Path
import numpy as np
from binding_reader import data
from passage_memory import corpus as source, measure as spans
from visual_reader.score import Bootstrap
from . import audit, compare, corpus, lessons, measure, review, sources, writer

check = data.check
MAIN = "both-11701"


def mean(records):
    return {k: float(np.mean([x[k] for x in records])) for k in records[0]}


def signals(sentence, prompt):
    toks = corpus.words(sentence)
    return dict(
        words=len(toks),
        empty=int(not sentence),
        retained=int(all(v in sentence for v in prompt.evidence)),
        single=int(all(sentence.count(v) == 1 for v in prompt.evidence)),
        copies=int(sentence in prompt.evidence),
        question=int(any(q in sentence for q in prompt.questions)),
    )


def measure_set(rows, targets, items):
    scores = []
    traces = []
    for row, w in zip(rows, items, strict=True):
        check(w["key"] == row.key, "order")
        s = w["sentence"]
        m = measure.score(s, targets[row.key]) if targets else {}
        scores.append({**m, **signals(s, row.prompt)})
        if "ids" in w:
            traces.append(
                dict(
                    terminated=int(w["ended"]),
                    covered=int(w["ended"] and w["covered"]),
                    interventions=w["forced"],
                    changed=int(w["forced"] > 0),
                    source_words=sum(p["kind"] >= 4 for p in w["pieces"]),
                    generated=sum(p["kind"] == 3 for p in w["pieces"]),
                )
            )
    return dict(n=len(items), **mean(scores), **(mean(traces) if traces else {})), scores


def evaluate(
    raw, base, path, prior, folder, reader, trained, binary, blind, reference, judgments, out
):
    groups = sources.groups(raw, base, path, prior, folder)
    replay = audit.replay(raw, base, folder, reader)
    verified = audit.outputs(groups, trained, binary, blind)
    print(
        "verified", replay, sum(len(x) for g in verified.values() for x in g.values()), flush=True
    )
    truth = {
        "real": corpus.german(raw, base, "test", labels=True),
        "known": lessons.samples("test"),
        "novel": lessons.samples("test", novel=True),
        "flip": lessons.samples("test", flip=True),
        "shift": lessons.samples("test", shift=True),
    }
    targets = {k: {r.key: r.target for r in rows} for k, rows in truth.items()}
    for name in ("real", "known", "novel"):
        targets[name + "_read"] = targets[name]
    targets["xquad"] = {}
    reals = truth["real"]
    boot = Bootstrap([r.group for r in reals], 11713)
    check(boot.n == 29, "articles")
    report = dict(replay=replay, sets={}, reference={}, reader={}, assessment={})
    detail = {}
    for name, rows in groups.items():
        dest = report["sets"][name] = {}
        variants = detail[name] = {}
        for label, items in verified[name].items():
            dest[label], variants[label] = measure_set(rows, targets[name], items)
    for label, joined in (("fact", False), ("question", True)):
        items = [
            dict(
                key=r.key,
                sentence=((r.prompt.questions[0] + " ") if joined else "") + r.prompt.evidence[0],
            )
            for r in reals
        ]
        report["sets"]["real"][label], detail["real"][label] = measure_set(
            reals, targets["real"], items
        )

    def column(label, metric="chrf", group="real"):
        return np.array([s[metric] for s in detail[group][label]])

    def pooled(mode):
        return np.mean([column(f"{mode}-{s}") for s in writer.SEEDS], axis=0)

    report["primary"] = dict(
        both=float(pooled("both").mean()),
        short=float(pooled("short").mean()),
        paired=boot.paired(pooled("both"), pooled("short")),
        seeds=[
            boot.paired(column(f"both-{seed}"), column(f"short-{seed}")) for seed in writer.SEEDS
        ],
        ablations={
            c: boot.paired(column(MAIN), column(c))
            for c in ("short", "clear", "slow", "unguarded", "question", "fact")
        },
        chosen_vs_reader=boot.paired(column(MAIN), column(MAIN, group="real_read")),
    )

    for name, rows in sources.original(raw, base).items():
        selected = data.read(folder / name / "selected.json")
        records = []
        for r in rows:
            found = selected[r.key]
            records.append(
                dict(
                    sources=all(
                        source.digest(t) == v["digest"]
                        for t, v in zip(r.contexts, found, strict=True)
                    ),
                    distinct=len({v["digest"] for v in found}) == len(found),
                    both=all(
                        a == v["answer"] for a, v in zip(r.prompt.evidence, found, strict=True)
                    ),
                    tokens=all(
                        corpus.words(a) == corpus.words(v["answer"])
                        for a, v in zip(r.prompt.evidence, found, strict=True)
                    ),
                    f1=np.mean(
                        [
                            spans.credit(v["answer"], [(a, 0)])["f1"]
                            for a, v in zip(r.prompt.evidence, found, strict=True)
                        ]
                    ),
                )
            )
        report["reader"][name] = mean(records)
    gold = data.examples(path, "xquad", True)
    report["reader"]["xquad"] = mean(
        [
            spans.credit(row.prompt.evidence[0], x.targets)
            for row, x in zip(groups["xquad"], gold, strict=True)
        ]
    )
    for name in ("flip", "shift"):
        same = []
        for i, (r, t) in enumerate(zip(truth["known"], truth[name], strict=True)):
            check(r.key == t.key, "intervention pairing")
            a = verified["known"][MAIN][i]["sentence"]
            b = verified[name][MAIN][i]["sentence"]
            if name == "flip":
                check(
                    t.target == r.target
                    and t.prompt.questions == r.prompt.questions[::-1]
                    and t.prompt.evidence == r.prompt.evidence[::-1],
                    "reversal",
                )
            else:
                check(
                    t.target != r.target
                    and t.prompt.questions == r.prompt.questions
                    and set(r.prompt.evidence).isdisjoint(t.prompt.evidence),
                    "replacement",
                )
            same.append(
                dict(
                    unchanged=a == b and bool(a),
                    both_exact=detail["known"][MAIN][i]["exact"] * detail[name][MAIN][i]["exact"],
                    old_absent=all(v not in b for v in r.prompt.evidence) and bool(b),
                )
            )
        report[name] = mean(same)
    for name, rows in compare.series(raw, base).items():
        pos = {r.key: i for i, r in enumerate(groups[name])}
        responses = review.reference(reference, name, rows)
        output = [dict(key=r.key, sentence=responses[r.key]) for r in rows]
        own = [verified[name][MAIN][pos[r.key]] for r in rows]
        ref, scores = measure_set(rows, targets[name], output)
        chosen, paired = measure_set(rows, targets[name], own)
        block = report["reference"][name] = dict(comparison=ref, writer=chosen)
        if name == "real":
            block["paired"] = boot.paired([x["chrf"] for x in paired], [x["chrf"] for x in scores])
    marks = data.read(judgments)
    for name in ("real", "xquad"):
        picked, packet = review.sample(name, raw, base, path, prior, blind, reference)
        report["assessment"][name] = review.assess(name, picked, packet, marks[name])
    data.write(out / "report.json", report)
    data.write(out / "detail.json", detail)
    print("primary", report["primary"]["paired"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in (
        "raw",
        "base",
        "path",
        "prior",
        "folder",
        "reader",
        "trained",
        "binary",
        "blind",
        "reference",
        "judgments",
        "out",
    ):
        p.add_argument(name, type=Path)
    evaluate(**vars(p.parse_args()))
